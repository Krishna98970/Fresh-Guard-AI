"use client";

import { useState } from "react";
import { Camera, Image as ImageIcon } from "lucide-react";
import InspectionFlow from "@/components/InspectionFlow";
import LiveCameraInspection from "@/components/LiveCameraInspection";
import { useSearchParams } from "next/navigation";

type InspectionMode = "photo" | "live";

export default function InspectionModes() {
  const [mode, setMode] = useState<InspectionMode>("photo");
  const searchParams = useSearchParams();
  const orderId = searchParams.get("orderId") ?? undefined;

  return (
    <div className="content-stack">
      <section className="page-heading">
        <div>
          <p className="eyebrow">Quality control · New inspection</p>
          <h1>Produce freshness inspection</h1>
          <p className="page-subtitle">Inspect a saved photo or scan tomatoes with your camera.</p>
        </div>
      </section>
      <div className="inspection-mode-tabs" role="tablist" aria-label="Inspection method">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "photo"}
          className={mode === "photo" ? "active" : ""}
          onClick={() => setMode("photo")}
        >
          <ImageIcon size={17} /> Photo Upload
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mode === "live"}
          className={mode === "live" ? "active" : ""}
          onClick={() => setMode("live")}
        >
          <Camera size={17} /> Live Camera
        </button>
      </div>
      {mode === "photo" ? <InspectionFlow orderId={orderId} /> : <LiveCameraInspection orderId={orderId} />}
    </div>
  );
}
