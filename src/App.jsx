import React, { useState, useEffect } from "react";
import { invoke } from "@tauri-apps/api/tauri";
import { listen } from "@tauri-apps/api/event";
import { open } from "@tauri-apps/api/shell";

function App() {
  const [url, setUrl] = useState("");
  const [processing, setProcessing] = useState(false);
  const [stage, setStage] = useState("");
  const [progress, setProgress] = useState(0);
  const [clips, setClips] = useState([]);
  const [vertical, setVertical] = useState(true);
  const [burnSubs, setBurnSubs] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const unlisten = listen("progress", (event) => {
      const { stage, percent } = event.payload;
      setStage(stage);
      setProgress(percent);
    });
    return () => {
      unlisten.then((fn) => fn());
    };
  }, []);

  const stageLabels = {
    download: "Mengunduh video...",
    transcribe: "Transkrip audio (GPU)...",
    detect: "Mencari momen viral...",
    clip: "Membuat klip...",
  };

  async function handleProcess() {
    if (!url.trim()) {
      setError("Masukkan link YouTube dulu");
      return;
    }
    setError("");
    setProcessing(true);
    setClips([]);
    setProgress(0);

    try {
      const result = await invoke("process_video", {
        url: url.trim(),
        vertical,
        burnSubs,
      });
      setClips(result.clips || []);
    } catch (e) {
      setError(String(e));
    } finally {
      setProcessing(false);
      setStage("");
      setProgress(0);
    }
  }

  async function openClip(path) {
    try {
      await open(path);
    } catch (e) {
      setError("Gagal buka file: " + e);
    }
  }

  async function openFolder(path) {
    const dir = path.substring(0, path.lastIndexOf("/"));
    try {
      await open(dir);
    } catch (e) {
      setError("Gagal buka folder: " + e);
    }
  }

  return (
    <div className="app">
      <div className="header">
        <h1>Loka Clipper</h1>
        <p>Clip video viral. Langsung dari laptop kamu.</p>
      </div>

      <div className="input-section">
        <div className="input-group">
          <input
            type="text"
            placeholder="Tempel link YouTube di sini..."
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            disabled={processing}
            onKeyDown={(e) => e.key === "Enter" && !processing && handleProcess()}
          />
          <button onClick={handleProcess} disabled={processing}>
            {processing ? "Memproses..." : "Buat Klip"}
          </button>
        </div>
        <div className="options">
          <label>
            <input
              type="checkbox"
              checked={vertical}
              onChange={(e) => setVertical(e.target.checked)}
              disabled={processing}
            />
            Format Vertical 9:16
          </label>
          <label>
            <input
              type="checkbox"
              checked={burnSubs}
              onChange={(e) => setBurnSubs(e.target.checked)}
              disabled={processing}
            />
            Subtitle Otomatis
          </label>
        </div>
        {error && (
          <p style={{ color: "#f87171", fontSize: 13, marginTop: 12 }}>
            {error}
          </p>
        )}
      </div>

      {processing && (
        <div className="progress-section">
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${progress * 100}%` }}
            />
          </div>
          <p className="progress-text">
            {stageLabels[stage] || "Memproses..."} {Math.round(progress * 100)}%
          </p>
        </div>
      )}

      <div className="clips-section">
        {clips.length === 0 ? (
          <div className="empty-state">
            <div style={{ fontSize: 48 }}>🎬</div>
            <p>Belum ada klip. Tempel link YouTube dan klik "Buat Klip".</p>
          </div>
        ) : (
          <div className="clips-grid">
            {clips.map((clip) => (
              <div key={clip.id} className="clip-card">
                <div className="clip-header">
                  <span className="clip-score">
                    🔥 {Math.round(clip.score * 100)}
                  </span>
                  <span className="clip-duration">
                    {Math.round(clip.duration)}s
                  </span>
                </div>
                <p className="clip-text">{clip.text}</p>
                <div className="clip-actions">
                  <button onClick={() => openClip(clip.path)}>▶ Putar</button>
                  <button onClick={() => openFolder(clip.path)}>📁 Folder</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
