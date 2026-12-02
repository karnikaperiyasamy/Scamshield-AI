import React, { useEffect, useRef, useState } from 'react';
import { Loader2, Mic, MicOff, Upload, Volume2, VolumeX } from 'lucide-react';
import { useLanguage } from '../../context/LanguageContext';

interface VoiceAssistantBarProps {
  onTranscript: (text: string) => void;
  textToRead?: string;
}

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((ev: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

interface SpeechRecognitionCtor {
  new (): SpeechRecognitionInstance;
}

export const VoiceAssistantBar: React.FC<VoiceAssistantBarProps> = ({
  onTranscript,
  textToRead,
}) => {
  const { lang } = useLanguage();
  const [listeningMode, setListeningMode] = useState<'idle' | 'speech' | 'recorder'>('idle');
  const [transcribing, setTranscribing] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const locale = lang === 'ta' ? 'ta-IN' : lang === 'hi' ? 'hi-IN' : 'en-IN';
  const labels = {
    en: {
      speak: 'Voice Input (EN/TA/HI)',
      stopSpeech: 'Stop Listening',
      stopRecord: 'Stop & Transcribe',
      transcribing: 'Transcribing…',
      uploadAudio: 'Upload Voice Clip',
      read: 'Read Aloud',
      stopRead: 'Stop Reading',
      noSpeech: 'No speech detected. Speak clearly closer to your microphone and try again.',
      micDenied:
        'Microphone permission is blocked or unavailable. Allow microphone access in browser settings or upload a voice clip.',
      fallbackToWhisper: 'Switched to microphone recording — speak now, then click Stop & Transcribe.',
      noAudioCapture:
        'Live voice recording is unavailable in this browser/environment. Please upload a voice clip or type/paste text.',
      ttsUnsupported: 'Voice read-aloud is unavailable in this browser.',
    },
    ta: {
      speak: 'குரல் உள்ளீடு (தமிழ்/EN)',
      stopSpeech: 'நிறுத்து',
      stopRecord: 'நிறுத்தி உரையாக்கு',
      transcribing: 'உரையாக மாற்றுகிறது…',
      uploadAudio: 'ஒலி கோப்பு பதிவேற்று',
      read: 'சத்தமாகப் படி',
      stopRead: 'படிப்பதை நிறுத்து',
      noSpeech: 'குரல் பதிவாகவில்லை. மைக்ரோஃபோன் அருகில் பேசி மீண்டும் முயற்சிக்கவும்.',
      micDenied:
        'மைக்ரோஃபோன் அனுமதி மறுக்கப்பட்டது அல்லது இல்லை. உலாவி அமைப்பில் அனுமதிக்கவும் அல்லது ஒலி கோப்பைப் பதிவேற்றவும்.',
      fallbackToWhisper: 'ஒலிப்பதிவுக்கு மாற்றப்பட்டது — பேசிவிட்டு Stop & Transcribe அழுத்தவும்.',
      noAudioCapture:
        'இந்த உலாவியில் நேரடி குரல் பதிவு இல்லை. ஒலி கோப்பைப் பதிவேற்றவும் அல்லது உரையைத் தட்டச்சு செய்யவும்.',
      ttsUnsupported: 'இந்த உலாவியில் சத்தமாகப் படிக்கும் வசதி இல்லை.',
    },
    hi: {
      speak: 'वॉइस इनपुट (हिन्दी/EN)',
      stopSpeech: 'सुनना बंद करें',
      stopRecord: 'रोकें और लिखें',
      transcribing: 'ऑडियो लिखा जा रहा है…',
      uploadAudio: 'ऑडियो क्लिप अपलोड करें',
      read: 'बोलकर सुनाएं',
      stopRead: 'पढ़ना बंद करें',
      noSpeech: 'कोई आवाज़ नहीं मिली। माइक के पास स्पष्ट बोलें और फिर से प्रयास करें।',
      micDenied:
        'माइक्रोफ़ोन अनुमति ब्लॉक या अनुपलब्ध है। ब्राउज़र सेटिंग्स में अनुमति दें या ऑडियो क्लिप अपलोड करें।',
      fallbackToWhisper: 'माइक रिकॉर्डिंग शुरू है — बोलने के बाद Stop & Transcribe पर क्लिक करें।',
      noAudioCapture:
        'इस ब्राउज़र/डिवाइस में लाइव वॉइस रिकॉर्डिंग उपलब्ध नहीं है। कृपया ऑडियो क्लिप अपलोड करें या टेक्स्ट टाइप करें।',
      ttsUnsupported: 'इस ब्राउज़र में बोलकर सुनाने की सुविधा उपलब्ध नहीं है।',
    },
  }[lang];

  useEffect(() => {
    return () => {
      try {
        recognitionRef.current?.stop();
      } catch {
        // Ignore cleanup errors
      }
      mediaStreamRef.current?.getTracks().forEach((t) => t.stop());
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const uploadBlobForTranscription = async (blob: Blob, filename: string) => {
    setTranscribing(true);
    setVoiceNote(null);
    try {
      const formData = new FormData();
      formData.append('file', blob, filename);
      formData.append('language', lang);
      const res = await fetch('/api/v1/extensions/voice/transcribe', {
        method: 'POST',
        body: formData,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setVoiceNote(data.detail || labels.noAudioCapture);
        return;
      }
      const transcript = (data.transcript || '').trim();
      if (transcript) {
        onTranscript(transcript);
      } else {
        setVoiceNote(labels.noSpeech);
      }
    } catch {
      setVoiceNote(labels.noAudioCapture);
    } finally {
      setTranscribing(false);
    }
  };

  const startMediaRecorderFallback = async (showNotice: boolean): Promise<boolean> => {
    if (
      typeof navigator === 'undefined' ||
      !navigator.mediaDevices ||
      !navigator.mediaDevices.getUserMedia ||
      typeof MediaRecorder === 'undefined'
    ) {
      return false;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      audioChunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) {
          audioChunksRef.current.push(ev.data);
        }
      };

      recorder.onstop = () => {
        const mimeType = recorder.mimeType || 'audio/webm';
        const blob = new Blob(audioChunksRef.current, { type: mimeType });
        mediaStreamRef.current?.getTracks().forEach((t) => t.stop());
        mediaStreamRef.current = null;
        setListeningMode('idle');
        if (blob.size > 0) {
          void uploadBlobForTranscription(blob, 'voice-input.webm');
        } else {
          setVoiceNote(labels.noSpeech);
        }
      };

      recorder.start();
      setListeningMode('recorder');
      if (showNotice) {
        setVoiceNote(labels.fallbackToWhisper);
      }
      return true;
    } catch {
      setVoiceNote(labels.micDenied);
      return true; // Handled cleanly with mic permission message
    }
  };

  const handleToggleMic = async () => {
    // Stop active session cleanly if already listening
    if (listeningMode === 'speech') {
      try {
        recognitionRef.current?.stop();
      } catch {
        // Ignore stop failure
      }
      setListeningMode('idle');
      return;
    }
    if (listeningMode === 'recorder') {
      try {
        mediaRecorderRef.current?.stop();
      } catch {
        setListeningMode('idle');
      }
      return;
    }

    setVoiceNote(null);

    const win = window as unknown as {
      SpeechRecognition?: SpeechRecognitionCtor;
      webkitSpeechRecognition?: SpeechRecognitionCtor;
    };
    const Rec = win.SpeechRecognition || win.webkitSpeechRecognition;

    if (!Rec) {
      const handled = await startMediaRecorderFallback(true);
      if (!handled) {
        setVoiceNote(labels.noAudioCapture);
      }
      return;
    }

    const recognition = new Rec();
    recognitionRef.current = recognition;
    recognition.lang = locale;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    setListeningMode('speech');

    let handledFallback = false;

    recognition.onresult = (event) => {
      const spoken = event.results?.[0]?.[0]?.transcript || '';
      if (spoken.trim()) {
        onTranscript(spoken.trim());
      }
      setListeningMode('idle');
    };

    recognition.onerror = async (ev) => {
      const errCode = ev?.error || '';
      setListeningMode('idle');

      if (errCode === 'aborted') return;
      if (errCode === 'no-speech') {
        setVoiceNote(labels.noSpeech);
        return;
      }
      if (errCode === 'not-allowed' || errCode === 'audio-capture') {
        setVoiceNote(labels.micDenied);
        return;
      }

      // e.g. 'network' or 'service-not-allowed' in Brave / Edge / Chrome WebView -> seamlessly fall back to MediaRecorder + Whisper
      handledFallback = true;
      const started = await startMediaRecorderFallback(true);
      if (!started) {
        setVoiceNote(labels.noAudioCapture);
      }
    };

    recognition.onend = () => {
      if (!handledFallback) {
        setListeningMode((prev) => (prev === 'speech' ? 'idle' : prev));
      }
    };

    try {
      recognition.start();
    } catch {
      setListeningMode('idle');
      const started = await startMediaRecorderFallback(true);
      if (!started) {
        setVoiceNote(labels.noAudioCapture);
      }
    }
  };

  const handleFileSelected = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    await uploadBlobForTranscription(file, file.name);
  };

  const handleSpeak = () => {
    if (!textToRead) return;
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      setVoiceNote(labels.ttsUnsupported);
      return;
    }
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(textToRead);
    utter.lang = locale;
    utter.onend = () => setSpeaking(false);
    utter.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utter);
  };

  const isListening = listeningMode !== 'idle';

  return (
    <div className="flex flex-wrap items-center gap-2">
      <button
        type="button"
        onClick={handleToggleMic}
        disabled={transcribing}
        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer disabled:opacity-60 ${
          isListening
            ? 'bg-red-50 text-red-800 border-red-300'
            : 'bg-slate-100 hover:bg-slate-200 text-slate-800 border-slate-300'
        }`}
      >
        {transcribing ? (
          <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-700" aria-hidden="true" />
        ) : isListening ? (
          <MicOff className="w-3.5 h-3.5" aria-hidden="true" />
        ) : (
          <Mic className="w-3.5 h-3.5 text-blue-700" aria-hidden="true" />
        )}
        <span>
          {transcribing
            ? labels.transcribing
            : listeningMode === 'recorder'
            ? labels.stopRecord
            : listeningMode === 'speech'
            ? labels.stopSpeech
            : labels.speak}
        </span>
      </button>

      <input
        ref={fileInputRef}
        type="file"
        accept="audio/*,.mp3,.wav,.m4a,.ogg,.webm"
        onChange={handleFileSelected}
        className="hidden"
        aria-label={labels.uploadAudio}
      />
      <button
        type="button"
        onClick={() => fileInputRef.current?.click()}
        disabled={transcribing || isListening}
        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 cursor-pointer disabled:opacity-60"
      >
        <Upload className="w-3.5 h-3.5 text-slate-600" aria-hidden="true" />
        <span>{labels.uploadAudio}</span>
      </button>

      {textToRead && (
        <button
          type="button"
          onClick={handleSpeak}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-blue-50 hover:bg-blue-100 text-blue-800 border border-blue-200 cursor-pointer"
        >
          {speaking ? (
            <VolumeX className="w-3.5 h-3.5" aria-hidden="true" />
          ) : (
            <Volume2 className="w-3.5 h-3.5" aria-hidden="true" />
          )}
          <span>{speaking ? labels.stopRead : labels.read}</span>
        </button>
      )}

      {voiceNote && <span className="text-[11px] text-amber-800 font-medium">{voiceNote}</span>}
    </div>
  );
};
