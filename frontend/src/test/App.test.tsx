import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import App from '../App';

const SAMPLE_ANALYSIS = {
  scan_id: null,
  saved_to_history: false,
  message_category: 'Bank Alert',
  requested_language: 'auto',
  detected_language: 'English',
  sender_information: '+919876543210',
  risk_category: 'HIGH RISK',
  risk_score: 92,
  confidence: 0.88,
  evidence_strength: 'strong',
  detected_indicators: [
    {
      code: 'OTP_CREDENTIAL_THEFT',
      category: 'OTP & Credential Theft',
      title: 'Requests sensitive OTP, PIN, CVV, or password',
      severity: 'high',
      description: 'Banks never ask for OTP via SMS.',
      matched_evidence: ['Share OTP 482910'],
    },
  ],
  highlighted_phrases: ['Share OTP 482910', 'http://sbi-kyc-update.xyz'],
  explanation: 'This message asks for an OTP under urgent account blocking threat.',
  sender_warnings: [
    {
      sender: '+919876543210',
      reason: 'Personal 10-digit mobile number used for an alleged bank alert.',
      severity: 'high',
    },
  ],
  url_warnings: [
    {
      url: 'http://sbi-kyc-update.xyz',
      reason: 'Domain is not an official SBI domain.',
      severity: 'high',
    },
  ],
  recommendations: {
    recommended_actions: ['Verify directly via official bank app'],
    actions_to_avoid: ['Do not share OTPs'],
  },
  limitations: ['No automated detector can guarantee a message is 100% safe.'],
  analysis_method: 'rule-based',
  detection_engine_version: 'module01-hybrid-1.0.0',
  ai_provider_status: 'ai_not_configured',
  analyzed_at: '2026-11-29T12:00:00Z',
};

function mockBaseFetch(customHandler?: (url: string, init?: RequestInit) => Promise<Response>) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url =
      typeof input === 'string'
        ? input
        : input instanceof URL
        ? input.toString()
        : input.url;
    if (url.endsWith('/supported-categories')) {
      return new Response(JSON.stringify({ categories: ['SMS', 'WhatsApp', 'Bank Alert'] }), {
        status: 200,
      });
    }
    if (url.endsWith('/supported-languages')) {
      return new Response(
        JSON.stringify({
          languages: [
            { code: 'auto', name: 'Auto Detect', priority: 'primary', status: 'supported' },
            { code: 'en', name: 'English', priority: 'primary', status: 'supported' },
            { code: 'ta', name: 'Tamil', priority: 'primary', status: 'supported' },
          ],
        }),
        { status: 200 }
      );
    }
    if (customHandler) {
      return customHandler(url, init);
    }
    return new Response(JSON.stringify({ detail: 'Not found' }), { status: 404 });
  });
}

describe('ScamShield AI Module 01 Frontend', () => {
  it('renders landing page and allows navigating to Message Safety as a guest', async () => {
    mockBaseFetch();
    window.history.pushState({}, '', '/');
    render(<App />);

    expect(
      screen.getByRole('heading', { name: /Think Before You Trust\. Stay Ahead of Scams\./i })
    ).toBeInTheDocument();

    const user = userEvent.setup();
    await user.click(screen.getByRole('link', { name: /Start Protecting Yourself/i }));

    expect(
      await screen.findByRole('heading', { name: /Message & Communication Safety/i })
    ).toBeInTheDocument();
  });

  it('switches UI language to Tamil cleanly from the navbar', async () => {
    mockBaseFetch();
    window.history.pushState({}, '', '/');
    render(<App />);

    const user = userEvent.setup();
    const langSelect = screen.getByLabelText(/Interface language/i);
    await user.selectOptions(langSelect, 'ta');

    expect(
      await screen.findByRole('link', { name: /பாதுகாப்பைத் தொடங்குங்கள்/i })
    ).toBeInTheDocument();
    await user.selectOptions(langSelect, 'en');
  });

  it('analyzes a suspicious message as guest, highlights phrases, copies report, and prompts on Save', async () => {
    const fetchMock = mockBaseFetch(async (url) => {
      if (url.endsWith('/message-intelligence/guest/analyze')) {
        return new Response(JSON.stringify(SAMPLE_ANALYSIS), { status: 200 });
      }
      return new Response(JSON.stringify({ detail: 'Unexpected' }), { status: 500 });
    });

    window.history.pushState({}, '', '/message-intelligence');
    render(<App />);

    const user = userEvent.setup();
    const writeTextMock = vi.spyOn(navigator.clipboard, 'writeText').mockResolvedValue(undefined);
    const textarea = await screen.findByLabelText(/Suspicious Message Content/i);
    await user.type(
      textarea,
      'URGENT: Share OTP 482910 at http://sbi-kyc-update.xyz'
    );
    await user.selectOptions(screen.getByLabelText(/Message Category/i), 'Bank Alert');
    await user.click(screen.getByRole('button', { name: /Analyze Message/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/v1/message-intelligence/guest/analyze',
        expect.objectContaining({ method: 'POST' })
      );
    });

    expect(await screen.findByText('HIGH RISK')).toBeInTheDocument();
    expect(screen.getByText('92/100')).toBeInTheDocument();
    expect(screen.getAllByText('Share OTP 482910').length).toBeGreaterThanOrEqual(1);

    await user.click(screen.getByRole('button', { name: /Copy Report/i }));
    expect(writeTextMock).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/Report Copied/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Save Analysis/i }));
    expect(
      await screen.findByRole('dialog', { name: /Sign in or Register to Save Analysis/i })
    ).toBeInTheDocument();
  });

  it('displays validation error on empty message and redirects protected route to login', async () => {
    mockBaseFetch();
    window.history.pushState({}, '', '/message-intelligence');
    render(<App />);

    const user = userEvent.setup();
    await user.click(await screen.findByRole('button', { name: /Analyze Message/i }));
    expect(
      await screen.findByText(/Please paste or enter a message to analyze/i)
    ).toBeInTheDocument();

    // Navigate to protected /history while unauthenticated -> redirected to /login
    await user.click(screen.getByRole('link', { name: /^Login$/i }));
    expect(
      await screen.findByRole('heading', { name: /Sign in to ScamShield AI/i })
    ).toBeInTheDocument();
  });

  it('validates registration form fields before submission', async () => {
    mockBaseFetch();
    window.history.pushState({}, '', '/register');
    render(<App />);

    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/Full name/i), 'A');
    await user.type(screen.getByLabelText(/Email address/i), 'invalid-email');
    await user.type(screen.getByLabelText(/^Password/i), 'weak');
    await user.click(screen.getByRole('button', { name: /Create Account/i }));

    expect(await screen.findByText(/Full name must be at least 2 characters/i)).toBeInTheDocument();
    expect(screen.getByText(/Enter a valid email address/i)).toBeInTheDocument();
    expect(screen.getByText(/Password must be at least 8 characters long/i)).toBeInTheDocument();
  });

  it('displays network error state gracefully when backend fails', async () => {
    mockBaseFetch(async (url) => {
      if (url.endsWith('/message-intelligence/guest/analyze')) {
        throw new Error('Network error');
      }
      return new Response('{}', { status: 200 });
    });

    window.history.pushState({}, '', '/message-intelligence');
    render(<App />);

    const user = userEvent.setup();
    await user.type(
      await screen.findByLabelText(/Suspicious Message Content/i),
      'Test offline message'
    );
    await user.click(screen.getByRole('button', { name: /Analyze Message/i }));

    expect(
      await screen.findByText(/Unable to reach the analysis service/i)
    ).toBeInTheDocument();
  });
});
