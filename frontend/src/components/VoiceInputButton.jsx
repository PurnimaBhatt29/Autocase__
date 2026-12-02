import { useEffect, useRef, useState } from 'react';
import { Loader2, Mic, Square } from 'lucide-react';
import { transcribeAudio } from '@/services/api';
import { cn } from '@/utils/cn';

export default function VoiceInputButton({ onTranscription, disabled = false, className }) {
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [error, setError] = useState('');

  const releaseStream = () => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  };

  useEffect(() => () => releaseStream(), []);

  const stopRecording = () => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop();
  };

  const startRecording = async () => {
    setError('');
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('Voice input is not supported by this browser.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onerror = () => {
        setError('Recording failed. Please try again.');
        setRecording(false);
        releaseStream();
      };
      recorder.onstop = async () => {
        try {
          // Everything after MediaRecorder.stop() is guarded. A browser that
          // supplies an invalid/empty chunk must show an inline error, never
          // leave an unhandled exception that can take down the React view.
          setRecording(false);
          releaseStream();
          const mimeType = recorder.mimeType || chunksRef.current[0]?.type || 'audio/webm';
          const audio = new Blob(chunksRef.current, { type: mimeType });
          chunksRef.current = [];
          if (!audio.size) {
            setError('The recording was empty. Please hold the microphone button and speak before stopping.');
            return;
          }

          setTranscribing(true);
          const data = await transcribeAudio(audio);
          if (!data?.transcript?.trim()) {
            throw new Error('No speech was detected. Please try again.');
          }
          onTranscription?.(data.transcript, data.language_code, data.language_name);
        } catch (requestError) {
          setError(
            requestError?.response?.data?.detail
            || requestError?.message
            || 'Voice transcription failed. Please try again.',
          );
        } finally {
          setTranscribing(false);
          recorderRef.current = null;
        }
      };
      recorder.start();
      setRecording(true);
    } catch (permissionError) {
      setError(permissionError.name === 'NotAllowedError'
        ? 'Microphone permission was denied.'
        : 'Could not access the microphone.');
      releaseStream();
    }
  };

  const busy = recording || transcribing;
  return (
    <div className="relative flex-shrink-0">
      <button
        type="button"
        onClick={recording ? stopRecording : startRecording}
        disabled={disabled || transcribing}
        aria-label={recording ? 'Stop recording' : 'Speak your query'}
        title={recording ? 'Stop recording' : 'Speak your query — language is detected automatically'}
        className={cn(
          'w-11 h-11 inline-flex items-center justify-center rounded-xl border transition-colors',
          recording
            ? 'bg-rose-500/15 border-rose-400/60 text-rose-300 animate-pulse'
            : 'bg-surface-raised border-surface-border text-slate-400 hover:text-primary-300 hover:border-primary-500/50',
          'disabled:opacity-50 disabled:cursor-not-allowed',
          className,
        )}
      >
        {transcribing ? <Loader2 className="h-4 w-4 animate-spin" /> : recording ? <Square className="h-3.5 w-3.5 fill-current" /> : <Mic className="h-4 w-4" />}
      </button>
      {error && (
        <p role="alert" className="absolute right-0 top-full mt-1 w-56 text-right text-xs text-rose-400 z-20">
          {error}
        </p>
      )}
      <span className="sr-only">{busy ? 'Voice input active' : 'Voice input detects your language automatically'}</span>
    </div>
  );
}
