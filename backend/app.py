import sys
import uuid
from pathlib import Path

import cv2
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from main import run_counting  # noqa: E402

STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
FRAMES_DIR = STORAGE_DIR / "frames"
OUTPUTS_DIR = STORAGE_DIR / "outputs"

for directory in (UPLOADS_DIR, FRAMES_DIR, OUTPUTS_DIR):
	directory.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="People Counting Through Custom Line")

app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

app.mount("/files", StaticFiles(directory=str(STORAGE_DIR)), name="files")


class RunRequest(BaseModel):
	video_id: str = Field(..., alias="id")
	line_start: list[int]
	line_end: list[int]
	conf: float = 0.35
	tracker: str = "bytetrack.yaml"


@app.get("/api/health")
def health_check() -> dict:
	return {"status": "ok"}


@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)) -> dict:
	if not file.filename:
		raise HTTPException(status_code=400, detail="Missing filename")

	video_id = uuid.uuid4().hex
	video_path = UPLOADS_DIR / f"{video_id}.mp4"

	with video_path.open("wb") as f:
		content = await file.read()
		f.write(content)

	cap = cv2.VideoCapture(str(video_path))
	ret, frame = cap.read()
	cap.release()

	if not ret:
		video_path.unlink(missing_ok=True)
		raise HTTPException(status_code=400, detail="Cannot read the first frame from video")

	frame_path = FRAMES_DIR / f"{video_id}.jpg"
	cv2.imwrite(str(frame_path), frame)

	height, width = frame.shape[:2]

	return {
		"id": video_id,
		"frame_url": f"/files/frames/{frame_path.name}",
		"width": width,
		"height": height,
	}


@app.post("/api/run")
def run_counting_api(payload: RunRequest) -> dict:
	if len(payload.line_start) != 2 or len(payload.line_end) != 2:
		raise HTTPException(status_code=400, detail="line_start/line_end must have 2 values each")

	video_path = UPLOADS_DIR / f"{payload.video_id}.mp4"
	if not video_path.exists():
		raise HTTPException(status_code=404, detail="Video not found")

	output_path = OUTPUTS_DIR / f"{payload.video_id}_result.mp4"
	json_path = OUTPUTS_DIR / f"{payload.video_id}_result.json"

	result = run_counting(
		source=str(video_path),
		output=str(output_path),
		line_start=(int(payload.line_start[0]), int(payload.line_start[1])),
		line_end=(int(payload.line_end[0]), int(payload.line_end[1])),
		conf=payload.conf,
		tracker=payload.tracker,
		show_preview=False,
		result_json_path=str(json_path),
	)

	return {
		"total_in": result["total_in"],
		"total_out": result["total_out"],
		"current_people": result["current_people"],
		"output_url": f"/files/outputs/{output_path.name}",
		"json_url": f"/files/outputs/{json_path.name}",
	}
