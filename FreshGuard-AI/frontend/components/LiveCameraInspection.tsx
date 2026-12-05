"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Image from "next/image";
import {
  AlertTriangle,
  Camera,
  Check,
  LoaderCircle,
  Pause,
  Play,
  Save,
  ScanLine,
  Square,
} from "lucide-react";
import { inspectLiveFrame } from "@/lib/api";
import type { Inspection, LiveProduceAnalysis } from "@/lib/types";

const SCAN_INTERVAL_MS = 2500;
const MAX_FRAME_WIDTH = 960;

type CapturedFrame = {
  blob: Blob;
  width: number;
  height: number;
};

function cameraErrorMessage(error: unknown): string {
  if (error instanceof DOMException) {
    if (error.name === "NotAllowedError" || error.name === "PermissionDeniedError") {
      return "Camera permission was denied. Allow camera access in your browser settings and try again.";
    }
    if (error.name === "NotFoundError" || error.name === "DevicesNotFoundError") {
      return "No camera was found on this device.";
    }
    if (error.name === "NotReadableError" || error.name === "TrackStartError") {
      return "The camera is unavailable or already in use by another application.";
    }
  }
  return error instanceof Error ? error.message : "The camera could not be started.";
}

function captureJpeg(video: HTMLVideoElement): Promise<CapturedFrame> {
  if (video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA || !video.videoWidth || !video.videoHeight) {
    return Promise.reject(new Error("The camera is still starting. Wait for the preview and try again."));
  }
  const scale = Math.min(1, MAX_FRAME_WIDTH / video.videoWidth);
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  const context = canvas.getContext("2d");
  if (!context) return Promise.reject(new Error("This browser could not capture a camera frame."));
  context.drawImage(video, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (blob?.type === "image/jpeg") {
          resolve({ blob, width: canvas.width, height: canvas.height });
        } else {
          reject(new Error("This browser could not encode the camera frame as JPEG."));
        }
      },
      "image/jpeg",
      0.82,
    );
  });
}

export default function LiveCameraInspection({ orderId }: { orderId?: string } = {}) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const cameraSessionRef = useRef(0);
  const inFlightRef = useRef(false);
  const latestFrameRef = useRef<Blob | null>(null);
  const framePreviewUrlRef = useRef<string | null>(null);
  const saveKeyRef = useRef<string | null>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [cameraReady, setCameraReady] = useState(false);
  const [previewRatio, setPreviewRatio] = useState("4 / 3");
  const [scanning, setScanning] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [analysis, setAnalysis] = useState<LiveProduceAnalysis | null>(null);
  const [savedInspection, setSavedInspection] = useState<Inspection | null>(null);
  const [latestFrameAvailable, setLatestFrameAvailable] = useState(false);
  const [framePreviewUrl, setFramePreviewUrl] = useState<string | null>(null);
  const [frameDimensions, setFrameDimensions] = useState<{ width: number; height: number } | null>(null);
  const [analyzedAt, setAnalyzedAt] = useState<string | null>(null);
  const [error, setError] = useState("");

  const clearFramePreview = useCallback(() => {
    if (framePreviewUrlRef.current) URL.revokeObjectURL(framePreviewUrlRef.current);
    framePreviewUrlRef.current = null;
    setFramePreviewUrl(null);
    setFrameDimensions(null);
    setAnalyzedAt(null);
  }, []);

  useEffect(() => {
    const video = videoRef.current;
    if (video && stream) {
      video.srcObject = stream;
      void video.play().catch((playError: unknown) => setError(cameraErrorMessage(playError)));
    }
    return () => {
      if (video?.srcObject === stream) video.srcObject = null;
    };
  }, [stream]);

  useEffect(() => () => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (framePreviewUrlRef.current) URL.revokeObjectURL(framePreviewUrlRef.current);
  }, []);

  const startCamera = useCallback(async () => {
    setError("");
    if (!window.isSecureContext && window.location.hostname !== "localhost") {
      setError("Camera access requires HTTPS. Open the secure Vercel site and try again.");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("This browser does not support camera access. Try a current browser over HTTPS.");
      return;
    }
    try {
      const nextStream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: { ideal: "environment" },
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      });
      cameraSessionRef.current += 1;
      streamRef.current = nextStream;
      setStream(nextStream);
      setCameraReady(false);
      setScanning(false);
      setAnalysis(null);
      setSavedInspection(null);
      setLatestFrameAvailable(false);
      latestFrameRef.current = null;
      saveKeyRef.current = null;
      clearFramePreview();
    } catch (cameraError) {
      setError(cameraErrorMessage(cameraError));
    }
  }, [clearFramePreview]);

  const stopCamera = useCallback(() => {
    cameraSessionRef.current += 1;
    setScanning(false);
    setCameraReady(false);
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setStream(null);
    setAnalysis(null);
    setSavedInspection(null);
    setLatestFrameAvailable(false);
    latestFrameRef.current = null;
    saveKeyRef.current = null;
    clearFramePreview();
  }, [clearFramePreview]);

  const scanNow = useCallback(async () => {
    const video = videoRef.current;
    if (!streamRef.current || !video || !cameraReady || inFlightRef.current) return;
    const cameraSession = cameraSessionRef.current;
    const scannedStream = streamRef.current;
    inFlightRef.current = true;
    setAnalyzing(true);
    setError("");
    try {
      const capturedFrame = await captureJpeg(video);
      const result = await inspectLiveFrame(capturedFrame.blob);
      if (cameraSession !== cameraSessionRef.current || streamRef.current !== scannedStream) return;
      const previewUrl = URL.createObjectURL(capturedFrame.blob);
      if (framePreviewUrlRef.current) URL.revokeObjectURL(framePreviewUrlRef.current);
      framePreviewUrlRef.current = previewUrl;
      setFramePreviewUrl(previewUrl);
      setFrameDimensions({ width: capturedFrame.width, height: capturedFrame.height });
      setAnalyzedAt(new Date().toLocaleTimeString());
      latestFrameRef.current = capturedFrame.blob;
      setLatestFrameAvailable(true);
      setAnalysis(result.analysis);
      setSavedInspection(null);
      saveKeyRef.current = null;
    } catch (scanError) {
      if (cameraSession !== cameraSessionRef.current || streamRef.current !== scannedStream) return;
      setScanning(false);
      setError(scanError instanceof Error ? scanError.message : "Frame analysis failed. Try Scan Now again.");
    } finally {
      inFlightRef.current = false;
      setAnalyzing(false);
    }
  }, [cameraReady]);

  useEffect(() => {
    if (!scanning) return;
    const firstScan = window.setTimeout(() => void scanNow(), 0);
    const interval = window.setInterval(() => void scanNow(), SCAN_INTERVAL_MS);
    return () => {
      window.clearTimeout(firstScan);
      window.clearInterval(interval);
    };
  }, [scanning, scanNow]);

  const saveInspection = useCallback(async () => {
    const frame = latestFrameRef.current;
    if (!frame || !analysis || inFlightRef.current) return;
    const cameraSession = cameraSessionRef.current;
    inFlightRef.current = true;
    setSaving(true);
    setError("");
    const idempotencyKey = saveKeyRef.current ?? crypto.randomUUID();
    saveKeyRef.current = idempotencyKey;
    try {
      const result = await inspectLiveFrame(frame, idempotencyKey, orderId);
      if (cameraSession !== cameraSessionRef.current) return;
      setAnalysis(result.analysis);
      setSavedInspection(result.inspection ?? null);
      setScanning(false);
      if (!result.inspection) {
        setError("The live analysis completed, but no saved inspection was returned. Please try saving again.");
      }
    } catch (saveError) {
      if (cameraSession !== cameraSessionRef.current) return;
      setError(saveError instanceof Error ? saveError.message : "The inspection could not be saved.");
    } finally {
      inFlightRef.current = false;
      setSaving(false);
    }
  }, [analysis, orderId]);

  return (
    <section className="live-camera-flow" aria-label="Live camera produce inspection">
      <div className="live-camera-layout">
        <div className="live-camera-main panel">
          <div className="live-camera-heading">
            <div>
              <p className="eyebrow">Gemini Vision · Live camera</p>
              <h2>Produce quality scan</h2>
            </div>
            <span className={`live-status ${scanning ? "is-scanning" : ""}`}>
              <span />{scanning ? "Scanning" : stream ? "Camera ready" : "Camera off"}
            </span>
          </div>

          <div
            className={`live-camera-preview ${stream ? "has-stream" : ""}`}
            style={stream ? { aspectRatio: previewRatio } : undefined}
          >
            {stream ? (
              <>
                <video
                  ref={videoRef}
                  autoPlay
                  muted
                  playsInline
                  onLoadedMetadata={(event) => {
                    const video = event.currentTarget;
                    if (video.videoWidth && video.videoHeight) {
                      setPreviewRatio(`${video.videoWidth} / ${video.videoHeight}`);
                    }
                    setCameraReady(true);
                  }}
                  aria-label="Live camera preview"
                />
                {scanning && <div className="live-scan-sweep" aria-hidden="true" />}
                {analyzing && (
                  <div className="live-analyzing-indicator">
                    <LoaderCircle size={15} /> Analyzing frame
                  </div>
                )}
              </>
            ) : (
              <div className="live-camera-empty">
                <Camera size={38} />
                <strong>Camera preview will appear here</strong>
                <span>Allow camera permission when your browser asks.</span>
              </div>
            )}
          </div>

          <div className="live-camera-controls">
            {!stream ? (
              <button type="button" className="button button-primary" onClick={startCamera}>
                <Camera size={17} /> Start Camera
              </button>
            ) : (
              <button type="button" className="button button-secondary" onClick={stopCamera}>
                <Square size={16} /> Stop Camera
              </button>
            )}
            {scanning ? (
              <button type="button" className="button button-secondary" onClick={() => setScanning(false)}>
                <Pause size={17} /> Pause Scanning
              </button>
            ) : (
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setScanning(true)}
                disabled={!stream || !cameraReady}
              >
                <Play size={17} /> Start Scanning
              </button>
            )}
            <button
              type="button"
              className="button button-secondary"
              onClick={() => void scanNow()}
              disabled={!stream || !cameraReady || analyzing || saving}
            >
              <ScanLine size={17} /> Scan Now
            </button>
          </div>
        </div>

        <aside className="live-camera-details panel">
          <div className="side-icon"><ScanLine size={20} /></div>
          <p className="eyebrow">Latest frame analysis</p>
          <h2>{analysis ? analysis.produce_type : "Ready when you are"}</h2>
          {analysis ? (
            <>
              {framePreviewUrl && (
                <div className="live-frame-result">
                  <Image
                    className="live-frame-image"
                    src={framePreviewUrl}
                    width={frameDimensions?.width ?? MAX_FRAME_WIDTH}
                    height={frameDimensions?.height ?? MAX_FRAME_WIDTH}
                    unoptimized
                    alt="Exact camera frame used for this produce analysis"
                  />
                  <span>Analyzed frame{analyzedAt ? ` · ${analyzedAt}` : ""}</span>
                </div>
              )}
              <div className="live-result-grid">
                <div className="live-result-field">
                  <span>Freshness</span>
                  <strong>{analysis.freshness}</strong>
                </div>
                <div className="live-result-field">
                  <span>Inspection decision</span>
                  <strong className={`live-decision-${analysis.inspection_decision.toLowerCase()}`}>
                    {analysis.inspection_decision}
                  </strong>
                </div>
              </div>
              <div className="live-quality-score">
                <span>Quality score</span>
                <strong>{analysis.quality_score}/100</strong>
              </div>
              {analysis.freshness === "Uncertain" && (
                <p className="live-neutral-score">Neutral placeholder score; the visible condition could not be assessed reliably.</p>
              )}
              <p className="live-analysis-explanation">{analysis.explanation}</p>
              <div className="live-defects">
                <strong>Visible defects</strong>
                {analysis.visible_defects.length > 0 ? (
                  <ul>{analysis.visible_defects.map((defect, index) => <li key={`${defect}-${index}`}>{defect}</li>)}</ul>
                ) : <p>No visible defects observed in this frame.</p>}
              </div>
              <p className="live-honesty-note">Visual estimate only. An external camera cannot determine internal rot.</p>
            </>
          ) : (
            <p className="live-analysis-explanation">
              Start scanning or capture one frame. Every result stays paired with the exact frame that was analyzed.
            </p>
          )}
          {analysis && (
            <button
              type="button"
              className="button button-primary full-width live-save-button"
              onClick={() => void saveInspection()}
              disabled={!latestFrameAvailable || saving || analyzing || Boolean(savedInspection)}
            >
              {saving ? <LoaderCircle className="live-spin" size={17} /> : savedInspection ? <Check size={17} /> : <Save size={17} />}
              {saving ? "Saving inspection..." : savedInspection ? "Saved to inspection history" : "Save inspection"}
            </button>
          )}
          {savedInspection && (
            <p className="live-saved-note">Inspection {savedInspection.inspectionId} is now in your warehouse history.</p>
          )}
        </aside>
      </div>

      {error && <div className="inline-error" role="alert"><AlertTriangle size={17} />{error}</div>}
      <div className="inspection-note live-camera-note">
        <AlertTriangle size={16} />
        <div>
          <strong>Camera and scanning</strong>
          <p>Automatic scans run every 2.5 seconds and never overlap. Frames are not stored unless you explicitly save a result. Camera access needs HTTPS, except on localhost.</p>
        </div>
      </div>
    </section>
  );
}
