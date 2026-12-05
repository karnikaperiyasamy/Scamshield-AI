import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { LanguageProvider } from '../context/LanguageContext';
import { VoiceAssistantBar } from '../components/extensions/VoiceAssistantBar';
import { RealTimeSafetyFlowsPanel } from '../components/extensions/RealTimeSafetyFlowsPanel';
import { EmergencyExtensionsPanel } from '../components/extensions/EmergencyExtensionsPanel';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('SafeSphere AI Extension Components', () => {
  it('renders VoiceAssistantBar, handles unavailable mic gracefully, and transcribes uploaded clip', async () => {
    const user = userEvent.setup();
    const onTranscript = vi.fn();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.endsWith('/voice/transcribe')) {
        return new Response(
          JSON.stringify({ transcript: 'Urgent share OTP to avoid block', language: 'en', provider: 'groq-whisper' }),
          { status: 200 }
        );
      }
      return new Response('{}', { status: 404 });
    });

    render(
      <AuthProvider>
        <LanguageProvider>
          <VoiceAssistantBar onTranscript={onTranscript} textToRead="Sample safety summary" />
        </LanguageProvider>
      </AuthProvider>
    );

    const micBtn = screen.getByRole('button', { name: /Voice Input/i });
    expect(micBtn).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Read Aloud/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Upload Voice Clip/i })).toBeInTheDocument();

    await user.click(micBtn);
    expect(
      screen.getByText(/Live voice recording is unavailable in this browser\/environment/i)
    ).toBeInTheDocument();

    const fileInput = screen.getByLabelText(/Upload Voice Clip/i) as HTMLInputElement;
    const clip = new File(['dummy audio'], 'scam-call.webm', { type: 'audio/webm' });
    await user.upload(fileInput, clip);

    await waitFor(() => {
      expect(onTranscript).toHaveBeenCalledWith('Urgent share OTP to avoid block');
    });
  });

  it('renders Pause-Before-Paying checklist, toggles Digital Arrest Mode, and checks caller number', async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.endsWith('/safety-flows')) {
        return new Response(
          JSON.stringify({
            pause_before_paying_checklist: [
              { id: 'c1', text: 'Did I verify the recipient independently?' },
              { id: 'c2', text: 'Am I remembering receiving money never needs PIN?' },
            ],
            digital_arrest_flow: {
              title: 'Digital Arrest Scams Are Fake',
              core_fact: 'Indian police NEVER conduct video-call arrests or demand bail.',
              steps: ['Disconnect the call immediately and dial 1930.'],
              official_helplines: [{ name: 'National Cyber Crime', contact: '1930' }],
            },
          }),
          { status: 200 }
        );
      }
      if (url.endsWith('/caller-check')) {
        return new Response(
          JSON.stringify({
            risk_category: 'SUSPICIOUS',
            risk_score: 55,
            signals: ['Matches common overseas VoIP prefix used in fake police calls.'],
            limitations: ['Caller ID can be spoofed; reputation check cannot replace verification.'],
          }),
          { status: 200 }
        );
      }
      return new Response('{}', { status: 404 });
    });

    render(<RealTimeSafetyFlowsPanel />);

    expect(
      await screen.findByText(/Did I verify the recipient independently\?/i)
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Digital Arrest Mode/i }));
    expect(screen.getByText(/Digital Arrest Scams Are Fake/i)).toBeInTheDocument();

    const phoneInput = screen.getByLabelText(/Phone number to check/i);
    await user.type(phoneInput, '+441234567890');
    await user.click(screen.getByRole('button', { name: /^Check Number$/i }));

    await waitFor(() => {
      expect(screen.getByText(/SUSPICIOUS \(55\/100\)/i)).toBeInTheDocument();
    });
  });

  it('generates Golden Hour Plan and cybercrime.gov.in draft on request', async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.endsWith('/golden-hour')) {
        return new Response(
          JSON.stringify({
            elapsed_minutes: 12,
            window_label: 'CRITICAL GOLDEN HOUR (< 1 hr)',
            urgency_guidance: 'Call 1930 and freeze beneficiary account immediately.',
            bank_guidance: {
              name: 'State Bank of India (SBI)',
              helpline: '1800 1234 / 1930',
              action: 'Block UPI and cards immediately.',
            },
            complaint_draft: 'To The Cyber Crime Cell (cybercrime.gov.in): UTR 123456789012',
            disclaimer: 'User-reviewed draft only; SafeSphere AI does not auto-file.',
          }),
          { status: 200 }
        );
      }
      return new Response('{}', { status: 404 });
    });

    render(<EmergencyExtensionsPanel isAuthenticated={false} />);

    await user.type(screen.getByPlaceholderText(/Describe what happened/i), 'Sent money to fake KYC link');
    await user.click(screen.getByRole('button', { name: /Generate Golden Hour Plan/i }));

    await waitFor(() => {
      expect(screen.getByText(/CRITICAL GOLDEN HOUR/i)).toBeInTheDocument();
      expect(screen.getByText(/State Bank of India \(SBI\): 1800 1234/i)).toBeInTheDocument();
      expect(screen.getByText(/To The Cyber Crime Cell \(cybercrime\.gov\.in\)/i)).toBeInTheDocument();
    });
  });
});
