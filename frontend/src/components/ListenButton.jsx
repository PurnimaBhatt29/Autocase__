import { useCallback, useEffect, useRef, useState } from 'react';
import { Square, Volume2 } from 'lucide-react';
import Button from '@/components/Button';

const MAX_CHUNK_LENGTH = 260;
let stopCurrentSpeech = null;

function getSpeechSynthesis() {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return null;
  return window.speechSynthesis;
}

function textForSpeech(markdown = '') {
  return markdown
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1') // Markdown links
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[?(?:Case \d+ )?Source \d+\]?/gi, '')
    .replace(/`{1,3}/g, '')
    .replace(/[*_#>|]/g, ' ')
    .replace(/https?:\/\/\S+/gi, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function splitIntoChunks(text) {
  const sentences = text.match(/[^.!?।]+[.!?।]+|[^.!?।]+$/g) || [text];
  const chunks = [];
  let current = '';

  const pushWords = (part) => {
    for (const word of part.trim().split(/\s+/)) {
      if (!word) continue;
      if (`${current} ${word}`.trim().length > MAX_CHUNK_LENGTH && current) {
        chunks.push(current);
        current = word;
      } else {
        current = `${current} ${word}`.trim();
      }
    }
  };

  for (const sentence of sentences) {
    if (`${current} ${sentence}`.trim().length <= MAX_CHUNK_LENGTH) {
      current = `${current} ${sentence}`.trim();
    } else {
      if (current) chunks.push(current);
      current = '';
      pushWords(sentence);
    }
  }
  if (current) chunks.push(current);
  return chunks;
}

/**
 * Reads generated legal answers with the browser's built-in Web Speech API.
 * Audio is created locally by the browser; no answer text is sent to a TTS service.
 */
export default function ListenButton({ content, languageCode = 'en', className = '' }) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isAvailable, setIsAvailable] = useState(false);
  const sessionRef = useRef(0);
  const mountedRef = useRef(false);

  const stop = useCallback((cancelSpeech = true) => {
    sessionRef.current += 1;
    if (cancelSpeech) getSpeechSynthesis()?.cancel();
    if (stopCurrentSpeech === stop) stopCurrentSpeech = null;
    if (mountedRef.current) setIsSpeaking(false);
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    setIsAvailable(Boolean(getSpeechSynthesis() && typeof SpeechSynthesisUtterance !== 'undefined'));
    return () => {
      mountedRef.current = false;
      // Do not cancel speech from an unrelated answer when this button unmounts.
      if (stopCurrentSpeech === stop) stop(true);
    };
  }, [stop]);

  const speak = useCallback(() => {
    const speech = getSpeechSynthesis();
    const text = textForSpeech(content);
    if (!speech || !text || typeof SpeechSynthesisUtterance === 'undefined') return;

    // Browser speech is global. Stop a prior AutoCase answer without dispatching a
    // DOM event, which keeps playback entirely separate from React routing/UI state.
    stopCurrentSpeech?.();

    const session = sessionRef.current + 1;
    sessionRef.current = session;
    const chunks = splitIntoChunks(text);
    let chunkIndex = 0;
    setIsSpeaking(true);
    stopCurrentSpeech = stop;

    const speakNext = () => {
      if (sessionRef.current !== session || !mountedRef.current) return;
      const chunk = chunks[chunkIndex++];
      if (!chunk) {
        if (stopCurrentSpeech === stop) stopCurrentSpeech = null;
        setIsSpeaking(false);
        return;
      }

      const utterance = new SpeechSynthesisUtterance(chunk);
      utterance.lang = languageCode || 'en';
      utterance.rate = 0.95;
      utterance.onend = () => speakNext();
      utterance.onerror = (event) => {
        if (sessionRef.current !== session || !mountedRef.current) return;
        if (event.error === 'interrupted' || event.error === 'canceled') return;
        if (stopCurrentSpeech === stop) stopCurrentSpeech = null;
        setIsSpeaking(false);
      };
      speech.speak(utterance);
    };

    speakNext();
  }, [content, languageCode, stop]);

  if (!isAvailable) return null;

  return (
    <Button
      type="button"
      onClick={isSpeaking ? stop : speak}
      variant="outline"
      size="sm"
      disabled={!content?.trim()}
      className={className}
      aria-label={isSpeaking ? 'Stop reading answer' : 'Listen to answer'}
    >
      {isSpeaking
        ? <><Square className="h-3.5 w-3.5 fill-current" /> Stop</>
        : <><Volume2 className="h-3.5 w-3.5" /> Listen</>
      }
    </Button>
  );
}
