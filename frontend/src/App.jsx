import { useEffect, useRef, useState } from "react";

const emptyCoords = { x1: "", y1: "", x2: "", y2: "" };

export default function App() {
  const [uploading, setUploading] = useState(false);
  const [videoId, setVideoId] = useState(null);
  const [frameUrl, setFrameUrl] = useState(null);
  const [frameSize, setFrameSize] = useState({ width: 0, height: 0 });
  const [coords, setCoords] = useState(emptyCoords);
  const [result, setResult] = useState(null);
  const [outputUrl, setOutputUrl] = useState(null);
  const [jsonUrl, setJsonUrl] = useState(null);
  const [error, setError] = useState(null);
  const [running, setRunning] = useState(false);

  const imgRef = useRef(null);
  const canvasRef = useRef(null);

  useEffect(() => {
    drawLine();
  }, [coords, frameUrl, frameSize]);

  const drawLine = () => {
    const img = imgRef.current;
    const canvas = canvasRef.current;
    if (!img || !canvas) {
      return;
    }

    const displayWidth = img.clientWidth;
    const displayHeight = img.clientHeight;
    canvas.width = displayWidth;
    canvas.height = displayHeight;

    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, displayWidth, displayHeight);

    const x1 = Number(coords.x1);
    const y1 = Number(coords.y1);
    const x2 = Number(coords.x2);
    const y2 = Number(coords.y2);

    if (!Number.isFinite(x1) || !Number.isFinite(y1) || !Number.isFinite(x2) || !Number.isFinite(y2)) {
      return;
    }

    if (frameSize.width === 0 || frameSize.height === 0) {
      return;
    }

    const scaleX = displayWidth / frameSize.width;
    const scaleY = displayHeight / frameSize.height;

    ctx.strokeStyle = "#00ffd0";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x1 * scaleX, y1 * scaleY);
    ctx.lineTo(x2 * scaleX, y2 * scaleY);
    ctx.stroke();
  };

  const handleUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }

    setUploading(true);
    setError(null);
    setResult(null);
    setOutputUrl(null);
    setJsonUrl(null);
    setCoords(emptyCoords);

    const form = new FormData();
    form.append("file", file);

    try {
      const response = await fetch("/api/upload", {
        method: "POST",
        body: form
      });

      if (!response.ok) {
        const text = await response.text();
        throw new Error(text || "Upload failed");
      }

      const data = await response.json();
      setVideoId(data.id);
      setFrameUrl(data.frame_url);
      setFrameSize({ width: data.width, height: data.height });
    } catch (err) {
      setError(err.message || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleCoordChange = (event) => {
    const { name, value } = event.target;
    setCoords((prev) => ({ ...prev, [name]: value }));
  };

  const resetLine = () => {
    setCoords(emptyCoords);
  };

  const runCounting = async () => {
    if (!videoId) {
      setError("Please upload a video first.");
      return;
    }

    const x1 = Number(coords.x1);
    const y1 = Number(coords.y1);
    const x2 = Number(coords.x2);
    const y2 = Number(coords.y2);

    if (![x1, y1, x2, y2].every(Number.isFinite)) {
      setError("Please enter valid numeric coordinates.");
      return;
    }

    setError(null);
    setRunning(true);

    try {
      const response = await fetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: videoId,
          line_start: [x1, y1],
          line_end: [x2, y2]
        })
      });

      if (!response.ok) {
        const text = await response.text();
        throw new Error(text || "Counting failed");
      }

      const data = await response.json();
      setResult({
        total_in: data.total_in,
        total_out: data.total_out,
        current_people: data.current_people
      });
      setOutputUrl(data.output_url);
      setJsonUrl(data.json_url);
    } catch (err) {
      setError(err.message || "Counting failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="app">
      <header className="hero">
        <h1>People Counting Through Custom Line</h1>
        <p>Upload a video, set two line points, and run counting with YOLO tracking.</p>
      </header>

      <section className="card">
        <h2>Upload video</h2>
        <input type="file" accept="video/*" onChange={handleUpload} />
        {uploading && <p className="muted">Uploading...</p>}
      </section>

      <section className="card">
        <h2>Preview first frame</h2>
        {frameUrl ? (
          <div className="frame-preview">
            <div className="frame-info">
              <span>Width: {frameSize.width}px</span>
              <span>Height: {frameSize.height}px</span>
            </div>
            <div className="frame-canvas">
              <img ref={imgRef} src={frameUrl} alt="First frame" onLoad={drawLine} />
              <canvas ref={canvasRef} />
            </div>
          </div>
        ) : (
          <p className="muted">Upload a video to preview the first frame.</p>
        )}
      </section>

      <section className="card">
        <h2>Line points</h2>
        <div className="coord-grid">
          <label>
            X1
            <input name="x1" value={coords.x1} onChange={handleCoordChange} type="number" />
          </label>
          <label>
            Y1
            <input name="y1" value={coords.y1} onChange={handleCoordChange} type="number" />
          </label>
          <label>
            X2
            <input name="x2" value={coords.x2} onChange={handleCoordChange} type="number" />
          </label>
          <label>
            Y2
            <input name="y2" value={coords.y2} onChange={handleCoordChange} type="number" />
          </label>
        </div>
        <div className="actions">
          <button type="button" className="secondary" onClick={resetLine}>
            Reset line
          </button>
          <button type="button" className="primary" onClick={runCounting} disabled={running}>
            {running ? "Running..." : "Run Counting"}
          </button>
        </div>
      </section>

      {error && <div className="error">{error}</div>}

      {result && (
        <section className="card">
          <h2>Results</h2>
          <div className="metrics">
            <div>
              <span>Total IN</span>
              <strong>{result.total_in}</strong>
            </div>
            <div>
              <span>Total OUT</span>
              <strong>{result.total_out}</strong>
            </div>
            <div>
              <span>Current people</span>
              <strong>{result.current_people}</strong>
            </div>
          </div>
        </section>
      )}

      {outputUrl && (
        <section className="card">
          <h2>Output video preview</h2>
          <video controls src={outputUrl} className="video-preview" />
          <div className="actions">
            <a className="secondary" href={outputUrl} download>
              Download output video
            </a>
            {jsonUrl && (
              <a className="secondary" href={jsonUrl} download>
                Download result JSON
              </a>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
