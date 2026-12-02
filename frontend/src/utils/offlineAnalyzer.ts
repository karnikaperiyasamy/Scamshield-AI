import type { DetectedIndicator, MessageAnalysisResponse } from '../types/api';

const OFFLINE_CACHE_KEY = 'scamshield_offline_guidance_cache_v1';

export function saveOfflineGuidanceCache(data: unknown): void {
  try {
    localStorage.setItem(OFFLINE_CACHE_KEY, JSON.stringify({ savedAt: new Date().toISOString(), data }));
  } catch {
    // Ignore storage quota errors
  }
}

export function loadOfflineGuidanceCache(): { savedAt: string; data: unknown } | null {
  try {
    const raw = localStorage.getItem(OFFLINE_CACHE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function analyzeMessageLocallyOffline(
  message: string,
  category: string,
  language: string
): MessageAnalysisResponse {
  const indicators: DetectedIndicator[] = [];
  const phrases: string[] = [];
  let score = 0;

  const otpMatch = message.match(/\b(share|send|enter|tell|provide)\b.{0,30}\b(otp|pin|cvv|password)\b/i);
  if (otpMatch) {
    phrases.push(otpMatch[0]);
    indicators.push({
      code: 'OFFLINE_OTP_REQUEST',
      category: 'Credential Risk',
      title: 'Possible request for OTP, PIN, or password',
      severity: 'high',
      description: 'Legitimate organizations never ask you to share an OTP, PIN, or CVV.',
      matched_evidence: [otpMatch[0]],
    });
    score += 55;
  }

  const threatMatch = message.match(/\b(blocked|frozen|suspended|digital arrest|cbi|warrant|customs)\b/i);
  if (threatMatch) {
    phrases.push(threatMatch[0]);
    indicators.push({
      code: 'OFFLINE_URGENCY_THREAT',
      category: 'Urgency & Intimidation',
      title: 'Urgent account block or authority threat detected',
      severity: 'high',
      description: 'Uses urgent fear or authority claims to pressure immediate compliance.',
      matched_evidence: [threatMatch[0]],
    });
    score += 30;
  }

  const linkMatch = message.match(/https?:\/\/[^\s]+|bit\.ly\/[^\s]+/i);
  if (linkMatch) {
    phrases.push(linkMatch[0]);
    indicators.push({
      code: 'OFFLINE_LINK',
      category: 'Link Safety',
      title: 'Contains clickable web link',
      severity: 'medium',
      description: 'Verify the exact domain independently before opening links while offline.',
      matched_evidence: [linkMatch[0]],
    });
    score += 20;
  }

  const capped = Math.min(100, score);
  const riskCategory =
    capped >= 60
      ? 'HIGH RISK'
      : capped >= 20 || indicators.length > 0
      ? 'SUSPICIOUS INDICATORS FOUND'
      : 'NO KNOWN RED FLAGS YET — STAY CAUTIOUS';

  return {
    scan_id: null,
    saved_to_history: false,
    message_category: category,
    requested_language: language,
    detected_language: language === 'auto' ? 'Offline Pattern Check' : language,
    sender_information: null,
    risk_category: riskCategory,
    risk_score: capped,
    confidence: indicators.length > 0 ? 0.65 : 0.45,
    evidence_strength: indicators.length >= 2 ? 'strong' : indicators.length === 1 ? 'moderate' : 'none',
    detected_indicators: indicators,
    highlighted_phrases: phrases,
    explanation:
      indicators.length > 0
        ? 'Offline local check detected suspicious phrases. Reconnect to run full online contextual AI verification.'
        : 'Offline local check found no common scam patterns, but online AI analysis could not run while disconnected.',
    sender_warnings: [],
    url_warnings: [],
    recommendations: {
      recommended_actions: [
        'Reconnect to the internet to run full AI contextual analysis before taking action.',
        'Verify any financial or account notice directly using your official bank app or helpline.',
        'In India, dial 1930 or visit cybercrime.gov.in if you suspect active fraud.',
      ],
      actions_to_avoid: [
        'Do not share OTPs, UPI PINs, or passwords.',
        'Do not pay urgent fees or scan QR codes to receive money.',
      ],
    },
    limitations: [
      'OFFLINE MODE: Only basic local pattern checks ran on your device. Online AI contextual reasoning was not executed.',
      'No automated tool can guarantee 100% safety.',
    ],
    analysis_method: 'rule-based',
    detection_engine_version: 'offline-local-fallback',
    ai_provider_status: 'offline_unavailable',
    analyzed_at: new Date().toISOString(),
  };
}
