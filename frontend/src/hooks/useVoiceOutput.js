/**
 * useVoiceOutput — Feature 4
 * Web Speech Synthesis API (TTS) hook.
 * Returns { speak, pause, resume, stop, speaking, paused, supported, setRate }
 */
import { useState, useRef, useCallback, useEffect } from 'react';

export function useVoiceOutput() {
  const [speaking, setSpeaking] = useState(false);
  const [paused, setPaused]     = useState(false);
  const [rate, setRate]         = useState(1.0);
  const utteranceRef = useRef(null);

  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (supported) window.speechSynthesis.cancel();
    };
  }, [supported]);

  const speak = useCallback((text) => {
    if (!supported || !text?.trim()) return;

    // Cancel any ongoing speech
    window.speechSynthesis.cancel();
    setPaused(false);

    // Strip markdown for cleaner TTS
    const clean = text
      .replace(/#{1,6}\s+/g, '')      // headings
      .replace(/\*\*(.+?)\*\*/g, '$1') // bold
      .replace(/\*(.+?)\*/g, '$1')     // italic
      .replace(/`{1,3}[^`]*`{1,3}/g, '') // code
      .replace(/\[(.+?)\]\(.+?\)/g, '$1') // links
      .replace(/>\s+/g, '')            // blockquotes
      .replace(/[-*+]\s+/g, '')        // list markers
      .trim();

    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.lang = 'en-IN';
    utterance.rate = rate;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    // Prefer a natural-sounding voice if available
    const voices = window.speechSynthesis.getVoices();
    const preferred = voices.find(v =>
      v.lang.startsWith('en') && (v.name.includes('Google') || v.name.includes('Natural'))
    ) || voices.find(v => v.lang.startsWith('en'));
    if (preferred) utterance.voice = preferred;

    utterance.onstart  = () => setSpeaking(true);
    utterance.onend    = () => { setSpeaking(false); setPaused(false); };
    utterance.onerror  = () => { setSpeaking(false); setPaused(false); };
    utterance.onpause  = () => setPaused(true);
    utterance.onresume = () => setPaused(false);

    utteranceRef.current = utterance;
    window.speechSynthesis.speak(utterance);
  }, [supported, rate]);

  const pause = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.pause();
    setPaused(true);
  }, [supported]);

  const resume = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.resume();
    setPaused(false);
  }, [supported]);

  const stop = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
    setPaused(false);
  }, [supported]);

  const restart = useCallback((text) => {
    stop();
    setTimeout(() => speak(text), 100);
  }, [stop, speak]);

  return { speak, pause, resume, stop, restart, speaking, paused, rate, setRate, supported };
}
