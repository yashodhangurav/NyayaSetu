"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Globe,
  ImagePlus,
  Mic,
  Paperclip,
  Send,
  Square,
  Volume2,
  X,
} from "lucide-react";
import { Button } from "@/components/dashboard/ui";
import { cn } from "@/lib/utils";

export interface AttachedImageItem {
  id: string;
  file: File;
  previewUrl: string;
}

export interface VoiceMessageAttachment {
  audioUrl: string;
  audioBlob?: Blob;
  durationSec: number;
  languageCode: string;
  languageLabel: string;
}

export interface ChatSubmitPayload {
  text: string;
  images: AttachedImageItem[];
  voiceNote?: VoiceMessageAttachment | null;
  inputLanguage: string;
}

interface ChatComposerProps {
  input: string;
  setInput: React.Dispatch<React.SetStateAction<string>>;
  inputLanguage: string;
  setInputLanguage: (lang: string) => void;
  onSend: (payload: ChatSubmitPayload) => void;
  onAttachFile: (file: File) => void;
  onNotify?: (message: string, type?: "success" | "info" | "warn") => void;
  streaming: boolean;
}

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  length: number;
  [index: number]: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionEventLike extends Event {
  resultIndex: number;
  results: {
    length: number;
    [index: number]: SpeechRecognitionResultLike;
  };
}

interface SpeechRecognitionErrorEventLike extends Event {
  error: string;
}

interface SpeechRecognitionInstance extends EventTarget {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: SpeechRecognitionErrorEventLike) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionInstance;

interface WindowWithSpeech extends Window {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
}

const CHAT_LANGUAGES: Array<{ code: string; label: string; bcp47: string }> = [
  { code: "auto", label: "Auto-detect", bcp47: "en-IN" },
  { code: "en", label: "English", bcp47: "en-IN" },
  { code: "hi", label: "हिन्दी (Hindi)", bcp47: "hi-IN" },
  { code: "kn", label: "ಕನ್ನಡ (Kannada)", bcp47: "kn-IN" },
  { code: "ta", label: "தமிழ் (Tamil)", bcp47: "ta-IN" },
  { code: "te", label: "తెలుగు (Telugu)", bcp47: "te-IN" },
  { code: "mr", label: "मराठी (Marathi)", bcp47: "mr-IN" },
  { code: "bn", label: "বাংলা (Bengali)", bcp47: "bn-IN" },
  { code: "ml", label: "മലയാളം (Malayalam)", bcp47: "ml-IN" },
  { code: "gu", label: "ગુજરાતી (Gujarati)", bcp47: "gu-IN" },
  { code: "pa", label: "ਪੰਜਾਬੀ (Punjabi)", bcp47: "pa-IN" },
  { code: "ur", label: "اردو (Urdu)", bcp47: "ur-IN" },
];

const MAX_IMAGES = 3;
const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const DEFAULT_BARS = [18, 32, 24, 48, 30, 56, 28, 42, 22, 36, 26, 20];

function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

export function ChatComposer({
  input,
  setInput,
  inputLanguage,
  setInputLanguage,
  onSend,
  onAttachFile,
  onNotify,
  streaming,
}: ChatComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const imageInputRef = useRef<HTMLInputElement>(null);

  const [attachedImages, setAttachedImages] = useState<AttachedImageItem[]>([]);
  const [voiceNote, setVoiceNote] = useState<VoiceMessageAttachment | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [interimTranscript, setInterimTranscript] = useState("");
  const [voiceHint, setVoiceHint] = useState<string | null>(null);
  const [waveformBars, setWaveformBars] = useState<number[]>(DEFAULT_BARS);
  const [isDragging, setIsDragging] = useState(false);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const audioContextRef = useRef<AudioContext | null>(null);
  const animFrameRef = useRef<number | null>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const recordingStartRef = useRef<number>(0);
  const cancelledRef = useRef<boolean>(false);
  const speechHadTranscriptRef = useRef<boolean>(false);

  // Auto-grow textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const nextHeight = Math.min(el.scrollHeight, 180);
    el.style.height = `${Math.max(nextHeight, 44)}px`;
  }, [input]);

  const cleanupRecordingResources = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (animFrameRef.current !== null) {
      cancelAnimationFrame(animFrameRef.current);
      animFrameRef.current = null;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onresult = null;
        recognitionRef.current.onerror = null;
        recognitionRef.current.onend = null;
        recognitionRef.current.stop();
      } catch {
        // Ignore stop errors when recognition already ended
      }
      recognitionRef.current = null;
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }
    setWaveformBars(DEFAULT_BARS);
  }, []);

  useEffect(() => {
    return () => {
      cleanupRecordingResources();
    };
  }, [cleanupRecordingResources]);

  const addImages = useCallback(
    (files: FileList | File[]) => {
      const incoming = Array.from(files).filter((f) => f.type.startsWith("image/"));
      if (incoming.length === 0) return;

      setAttachedImages((prev) => {
        const remainingSlots = MAX_IMAGES - prev.length;
        if (remainingSlots <= 0) {
          onNotify?.(`Maximum ${MAX_IMAGES} images can be attached at once.`, "warn");
          return prev;
        }
        const next: AttachedImageItem[] = [];
        for (const file of incoming.slice(0, remainingSlots)) {
          if (file.size > MAX_IMAGE_BYTES) {
            onNotify?.(`"${file.name}" exceeds the 10 MB image size limit.`, "warn");
            continue;
          }
          next.push({
            id: `img_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
            file,
            previewUrl: URL.createObjectURL(file),
          });
        }
        return [...prev, ...next];
      });
    },
    [onNotify],
  );

  const removeImage = (id: string) => {
    setAttachedImages((prev) => {
      const target = prev.find((item) => item.id === id);
      if (target) {
        URL.revokeObjectURL(target.previewUrl);
      }
      return prev.filter((item) => item.id !== id);
    });
  };

  const removeVoiceNote = () => {
    if (voiceNote?.audioUrl) {
      URL.revokeObjectURL(voiceNote.audioUrl);
    }
    setVoiceNote(null);
    setVoiceHint(null);
  };

  const stopRecording = useCallback((cancel = false) => {
    cancelledRef.current = cancel;
    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== "inactive") {
      try {
        recorder.stop();
      } catch {
        cleanupRecordingResources();
      }
    } else {
      cleanupRecordingResources();
    }
    setIsRecording(false);
    setInterimTranscript("");
  }, [cleanupRecordingResources]);

  const startRecording = async () => {
    if (isRecording || streaming) return;
    setVoiceHint(null);
    setInterimTranscript("");
    cancelledRef.current = false;
    speechHadTranscriptRef.current = false;

    if (!navigator.mediaDevices?.getUserMedia) {
      setVoiceHint("Microphone recording is not supported in this browser.");
      onNotify?.("Microphone recording is not supported in this browser.", "warn");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      audioChunksRef.current = [];

      // Live audio level visualization via Web Audio API
      try {
        const ctx = new AudioContext();
        audioContextRef.current = ctx;
        const source = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 32;
        source.connect(analyser);
        const data = new Uint8Array(analyser.frequencyBinCount);

        const updateBars = () => {
          analyser.getByteFrequencyData(data);
          const bars = Array.from({ length: 12 }, (_, idx) => {
            const val = data[idx % data.length] ?? 0;
            return Math.max(18, Math.min(100, Math.round((val / 255) * 100)));
          });
          setWaveformBars(bars);
          animFrameRef.current = requestAnimationFrame(updateBars);
        };
        animFrameRef.current = requestAnimationFrame(updateBars);
      } catch {
        // AudioContext visualization is optional
      }

      const selectedLang =
        CHAT_LANGUAGES.find((l) => l.code === inputLanguage) ?? CHAT_LANGUAGES[0];

      // Real SpeechRecognition if supported by browser (Chrome, Edge, Safari)
      const speechWindow = window as WindowWithSpeech;
      const RecognitionCtor =
        speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;

      if (RecognitionCtor) {
        try {
          const recognition = new RecognitionCtor();
          recognition.continuous = true;
          recognition.interimResults = true;
          recognition.lang = selectedLang.bcp47;

          recognition.onresult = (event: SpeechRecognitionEventLike) => {
            let finalChunk = "";
            let interimChunk = "";
            for (let i = event.resultIndex; i < event.results.length; i += 1) {
              const result = event.results[i];
              const transcriptText = result[0]?.transcript ?? "";
              if (result.isFinal) {
                finalChunk += transcriptText;
              } else {
                interimChunk += transcriptText;
              }
            }
            if (finalChunk.trim()) {
              speechHadTranscriptRef.current = true;
              setInput((prev) => {
                const base = prev.trim();
                return base ? `${base} ${finalChunk.trim()}` : finalChunk.trim();
              });
            }
            setInterimTranscript(interimChunk.trim());
          };

          recognition.onerror = (event: SpeechRecognitionErrorEventLike) => {
            if (event.error !== "no-speech" && event.error !== "aborted") {
              setVoiceHint(
                "Audio recorded, but live speech-to-text was unavailable in this browser. You can type or edit your message below.",
              );
            }
          };

          recognition.start();
          recognitionRef.current = recognition;
        } catch {
          setVoiceHint("Live speech-to-text could not start; recording audio clip.");
        }
      } else {
        setVoiceHint(
          "Audio clip recording active. Type your message below if your browser lacks live speech recognition.",
        );
      }

      const preferredMime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : MediaRecorder.isTypeSupported("audio/mp4")
          ? "audio/mp4"
          : "";
      const recorder = preferredMime
        ? new MediaRecorder(stream, { mimeType: preferredMime })
        : new MediaRecorder(stream);

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) {
          audioChunksRef.current.push(ev.data);
        }
      };

      recorder.onstop = () => {
        const elapsed = Math.max(
          1,
          Math.round((Date.now() - recordingStartRef.current) / 1000),
        );
        const wasCancelled = cancelledRef.current;
        const mimeType = recorder.mimeType || "audio/webm";
        const blob = new Blob(audioChunksRef.current, { type: mimeType });

        cleanupRecordingResources();
        mediaRecorderRef.current = null;

        if (!wasCancelled && blob.size > 0) {
          if (voiceNote?.audioUrl) {
            URL.revokeObjectURL(voiceNote.audioUrl);
          }
          const audioUrl = URL.createObjectURL(blob);
          setVoiceNote({
            audioUrl,
            audioBlob: blob,
            durationSec: elapsed,
            languageCode: selectedLang.code,
            languageLabel: selectedLang.label,
          });
          if (!speechHadTranscriptRef.current && !RecognitionCtor) {
            setVoiceHint(
              "Voice clip attached. Type or summarize your question below so Qwen 3.5 can process it in any language.",
            );
          }
        }
      };

      recordingStartRef.current = Date.now();
      setRecordingSeconds(0);
      setIsRecording(true);
      timerRef.current = setInterval(() => {
        setRecordingSeconds(Math.floor((Date.now() - recordingStartRef.current) / 1000));
      }, 500);

      recorder.start(250);
      mediaRecorderRef.current = recorder;
    } catch {
      cleanupRecordingResources();
      setIsRecording(false);
      setVoiceHint("Microphone permission denied or no audio input device found.");
      onNotify?.("Please allow microphone access to record a voice message.", "warn");
    }
  };

  const toggleRecording = () => {
    if (isRecording) {
      stopRecording(false);
    } else {
      void startRecording();
    }
  };

  const submitCurrent = () => {
    if (streaming || isRecording) return;
    const text = input.trim();
    if (!text && attachedImages.length === 0 && !voiceNote) return;

    const currentImages = attachedImages;
    const currentVoice = voiceNote;

    // Clear composer state without revoking URLs that ChatPage keeps for message bubble rendering
    setInput("");
    setAttachedImages([]);
    setVoiceNote(null);
    setVoiceHint(null);

    onSend({
      text,
      images: currentImages,
      voiceNote: currentVoice,
      inputLanguage,
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submitCurrent();
    }
  };

  const handleDocFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      onAttachFile(file);
      e.target.value = "";
    }
  };

  const handleImageFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      addImages(e.target.files);
      e.target.value = "";
    }
  };

  const handlePaste = (e: React.ClipboardEvent<HTMLTextAreaElement>) => {
    const files = e.clipboardData?.files;
    if (files && files.length > 0) {
      const hasImages = Array.from(files).some((f) => f.type.startsWith("image/"));
      if (hasImages) {
        e.preventDefault();
        addImages(files);
      }
    }
  };

  const canSend =
    !streaming &&
    !isRecording &&
    (Boolean(input.trim()) || attachedImages.length > 0 || Boolean(voiceNote));

  return (
    <div
      className="w-full"
      onDragOver={(e) => {
        if (e.dataTransfer?.types?.includes("Files")) {
          e.preventDefault();
          setIsDragging(true);
        }
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        if (e.dataTransfer.files?.length) {
          const imagesOnly = Array.from(e.dataTransfer.files).filter((f) =>
            f.type.startsWith("image/"),
          );
          if (imagesOnly.length > 0) {
            addImages(imagesOnly);
          } else {
            onAttachFile(e.dataTransfer.files[0]);
          }
        }
      }}
    >
      {/* Live Voice Recording Indicator */}
      {isRecording && (
        <div className="mb-2 rounded-[2px] border border-[#c0392b]/40 bg-[#fdf2f0] px-3.5 py-2.5 text-xs text-[#c0392b] animate-in-up">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="size-2 shrink-0 rounded-full bg-[#c0392b] animate-ping" />
              <span className="font-mono font-semibold shrink-0">
                REC {formatDuration(recordingSeconds)}
              </span>
              <div className="flex items-end gap-0.5 h-5" aria-hidden="true">
                {waveformBars.map((pct, i) => (
                  <span
                    key={i}
                    style={{ height: `${pct}%` }}
                    className="w-1 bg-[#c0392b]/80 transition-all duration-75"
                  />
                ))}
              </div>
              {interimTranscript && (
                <span className="truncate italic text-[#5b4a3b]">
                  “{interimTranscript}”
                </span>
              )}
            </div>
            <div className="flex items-center gap-3 shrink-0">
              <button
                type="button"
                onClick={() => stopRecording(true)}
                className="text-[11px] font-medium text-[#5b4a3b] hover:text-[#2a1c12] hover:underline cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => stopRecording(false)}
                className="flex items-center gap-1 rounded-[2px] bg-[#c0392b] px-2.5 py-1 font-semibold text-[11px] text-[#fffaf2] hover:bg-[#a93226] cursor-pointer"
              >
                <Square className="size-2.5 fill-current" /> Done
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Voice Message Attachment Preview */}
      {voiceNote && !isRecording && (
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2 rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/45 px-3 py-2 text-xs">
          <div className="flex flex-wrap items-center gap-2.5 min-w-0">
            <span className="inline-flex items-center gap-1 rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-2 py-0.5 font-mono text-[11px] text-[#2a1c12]">
              <Volume2 className="size-3.5 text-[#9a6a35]" aria-hidden="true" />
              Voice · {formatDuration(voiceNote.durationSec)}
            </span>
            <span className="font-mono text-[10.5px] text-[#5b4a3b]">
              {voiceNote.languageLabel}
            </span>
            <audio controls src={voiceNote.audioUrl} className="h-8 max-w-[220px]" />
          </div>
          <button
            type="button"
            onClick={removeVoiceNote}
            aria-label="Remove voice recording"
            className="rounded-[2px] p-1 text-[#85725f] hover:bg-[#fffaf2] hover:text-[#2a1c12] cursor-pointer"
          >
            <X className="size-3.5" aria-hidden="true" />
          </button>
        </div>
      )}

      {/* Voice / Speech Hint */}
      {voiceHint && (
        <p className="mb-2 rounded-[2px] border border-[#e2d5c1] bg-[#fff8e7] px-3 py-1.5 text-[11px] text-[#6a4d2b]">
          {voiceHint}
        </p>
      )}

      {/* Uploaded Image Thumbnails */}
      {attachedImages.length > 0 && (
        <div className="mb-2 flex flex-wrap items-center gap-2">
          {attachedImages.map((img) => (
            <div
              key={img.id}
              className="group relative flex items-center gap-2 rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-1.5 pr-7 shadow-xs"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={img.previewUrl}
                alt={img.file.name}
                className="size-11 rounded-[2px] object-cover border border-[#e2d5c1]"
              />
              <div className="min-w-0 max-w-[140px]">
                <p className="truncate text-[11px] font-medium text-[#2a1c12]">
                  {img.file.name}
                </p>
                <p className="text-[10px] font-mono text-[#85725f]">
                  Qwen 3.5 Vision · {(img.file.size / 1024).toFixed(0)} KB
                </p>
              </div>
              <button
                type="button"
                onClick={() => removeImage(img.id)}
                aria-label={`Remove ${img.file.name}`}
                className="absolute top-1 right-1 rounded-[2px] p-0.5 text-[#85725f] hover:bg-[#ebe1d1]/60 hover:text-[#2a1c12] cursor-pointer"
              >
                <X className="size-3.5" aria-hidden="true" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Hidden File Inputs */}
      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,.png,.jpg,.jpeg,.doc,.docx"
        className="hidden"
        onChange={handleDocFileChange}
      />
      <input
        ref={imageInputRef}
        type="file"
        accept="image/png,image/jpeg,image/webp,image/gif"
        multiple
        className="hidden"
        onChange={handleImageFileChange}
      />

      {/* Composer Input Box */}
      <div
        className={cn(
          "rounded-[2px] border bg-[#fffaf2] p-1.5 shadow-[0_1px_2px_rgba(42,28,18,0.04)] transition-all focus-within:border-[#9a6a35] focus-within:ring-1 focus-within:ring-[#9a6a35]",
          isDragging ? "border-dashed border-[#9a6a35] bg-[#ebe1d1]/30" : "border-[#e2d5c1]",
        )}
      >
        <div className="flex items-end gap-1">
          {/* Upload Image(s) for Qwen 3.5 4B Problem Understanding */}
          <button
            type="button"
            onClick={() => imageInputRef.current?.click()}
            aria-label="Upload image to understand problem"
            title="Upload image(s) (notice, challan, screenshot, photo) for Qwen 3.5 Vision"
            className="grid size-9 shrink-0 place-items-center rounded-[2px] text-[#85725f] hover:bg-[#ebe1d1]/50 hover:text-[#2a1c12] transition-colors cursor-pointer"
          >
            <ImagePlus className="size-4" aria-hidden="true" />
          </button>

          {/* Scan & Explain Document OCR (existing PDF/Notice flow untouched) */}
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            aria-label="Scan & Explain document"
            title="Scan & Explain document (PDF, DOC, notice)"
            className="grid size-9 shrink-0 place-items-center rounded-[2px] text-[#85725f] hover:bg-[#ebe1d1]/50 hover:text-[#2a1c12] transition-colors cursor-pointer"
          >
            <Paperclip className="size-4" aria-hidden="true" />
          </button>

          {/* Auto-growing Textarea */}
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            onPaste={handlePaste}
            rows={1}
            maxLength={2000}
            placeholder={
              attachedImages.length > 0
                ? "Add a question about the image(s) or press Send to analyze..."
                : "Describe your problem or upload an image in any language..."
            }
            aria-label="Describe your problem or upload an image in any language"
            className="max-h-44 min-h-[44px] flex-1 resize-none bg-transparent px-2 py-2.5 text-xs sm:text-sm leading-relaxed text-[#2a1c12] placeholder:text-[#85725f]/60 focus:outline-none"
          />

          {/* Voice Input Mic */}
          <button
            type="button"
            onClick={toggleRecording}
            aria-label={isRecording ? "Stop voice recording" : "Record voice message"}
            title={isRecording ? "Stop recording" : "Record voice message (speech-to-text + audio)"}
            className={cn(
              "grid size-9 shrink-0 place-items-center rounded-[2px] transition-colors cursor-pointer",
              isRecording
                ? "bg-[#c0392b] text-[#fffaf2]"
                : "text-[#85725f] hover:bg-[#ebe1d1]/50 hover:text-[#2a1c12]",
            )}
          >
            <Mic className="size-4" aria-hidden="true" />
          </button>

          {/* Send Button */}
          <Button
            type="button"
            size="sm"
            variant="primary"
            onClick={submitCurrent}
            disabled={!canSend}
            className="size-9 !px-0 rounded-[2px] shrink-0"
            aria-label="Send query"
          >
            <Send className="size-3.5" aria-hidden="true" />
          </Button>
        </div>

        {/* Bottom Composer Toolbar: Multilingual Language Picker + Capabilities Hint */}
        <div className="mt-1 flex flex-wrap items-center justify-between gap-2 border-t border-[#e2d5c1]/60 px-2 pt-1.5 text-[11px] text-[#85725f]">
          <label className="inline-flex items-center gap-1.5">
            <Globe className="size-3 text-[#9a6a35]" aria-hidden="true" />
            <span className="sr-only">Input and response language</span>
            <select
              value={inputLanguage}
              onChange={(e) => setInputLanguage(e.target.value)}
              aria-label="Select language for voice and multilanguage processing"
              className="rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/70 px-1.5 py-0.5 text-[11px] font-medium text-[#2a1c12] focus:border-[#9a6a35] focus:outline-none cursor-pointer"
            >
              {CHAT_LANGUAGES.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.label}
                </option>
              ))}
            </select>
          </label>
          <span className="font-mono text-[10px] text-[#85725f]">
            Image & multilingual understanding: Qwen 3.5 (4B) · Drop or paste images
          </span>
        </div>
      </div>

      {/* Static Disclaimer Line beneath - shown once only */}
      <p className="mt-2 text-center text-[11px] leading-relaxed text-[#85725f]">
        Legal information, not legal advice. Confirm with an advocate for your situation.
      </p>
    </div>
  );
}
