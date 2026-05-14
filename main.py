import argparse
import json
import os

import cv2
from ultralytics import YOLO


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description="People counting through a line in video.")
	parser.add_argument("--source", required=True, help="Path to input video file.")
	parser.add_argument("--output", default="outputs/result.mp4", help="Path to output video file.")
	parser.add_argument("--line-position", type=float, default=0.5, help="Line position as ratio of frame height.")
	parser.add_argument(
		"--line-points",
		default=None,
		help="Counting line as x1,y1,x2,y2 (e.g., 300,500,900,300).",
	)
	parser.add_argument("--conf", type=float, default=0.35, help="Confidence threshold.")
	parser.add_argument("--tracker", default="bytetrack.yaml", help="Tracker config (bytetrack.yaml or botsort.yaml).")
	return parser.parse_args()


def ensure_output_dir(output_path: str) -> None:
	output_dir = os.path.dirname(output_path)
	if output_dir:
		os.makedirs(output_dir, exist_ok=True)


def parse_line_points(points_str: str) -> tuple[int, int, int, int]:
	parts = [p.strip() for p in points_str.split(",") if p.strip()]
	if len(parts) != 4:
		raise ValueError("--line-points must have 4 comma-separated values: x1,y1,x2,y2")
	# Accept ints or floats in CLI, but store as ints for drawing.
	return tuple(int(float(p)) for p in parts)  # type: ignore[return-value]


def get_line_side(point: tuple[int, int], line_start: tuple[int, int], line_end: tuple[int, int]) -> int:
	px, py = point
	x1, y1 = line_start
	x2, y2 = line_end
	# Cross product sign gives which side of the infinite line the point is on.
	cross = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
	if cross > 0:
		return 1
	if cross < 0:
		return -1
	return 0


def run_counting(
	source: str,
	output: str,
	line_start: tuple[int, int],
	line_end: tuple[int, int],
	conf: float,
	tracker: str,
	show_preview: bool = True,
	result_json_path: str = "outputs/count_result.json",
) -> dict:
	ensure_output_dir(output)

	cap = cv2.VideoCapture(source)
	if not cap.isOpened():
		raise RuntimeError(f"Cannot open video source: {source}")

	width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
	height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
	fps = cap.get(cv2.CAP_PROP_FPS)
	if not fps or fps <= 0:
		fps = 25.0

	# Prefer codecs that browsers can play; fall back if unavailable.
	writer = None
	for codec in ("avc1", "H264", "mp4v"):
		fourcc = cv2.VideoWriter_fourcc(*codec)
		candidate = cv2.VideoWriter(output, fourcc, fps, (width, height))
		if candidate.isOpened():
			writer = candidate
			break

	if writer is None:
		cap.release()
		raise RuntimeError("Cannot create VideoWriter with available codecs")

	model = YOLO("yolov8n.pt")

	last_y = {}
	last_side = {}
	total_in = 0
	total_out = 0

	while True:
		ret, frame = cap.read()
		if not ret:
			break

		results = model.track(
			frame,
			persist=True,
			conf=conf,
			tracker=tracker,
			classes=[0],
			verbose=False,
		)

		boxes = results[0].boxes if results else None
		if boxes is not None and boxes.id is not None:
			for box, track_id, cls_id in zip(boxes.xyxy, boxes.id, boxes.cls):
				if int(cls_id) != 0:
					continue

				x1, y1, x2, y2 = [int(v) for v in box.tolist()]
				center_x = int((x1 + x2) / 2)
				center_y = int((y1 + y2) / 2)
				track_id = int(track_id)

				# Track side changes to avoid double counting near the line.
				current_side = get_line_side((center_x, center_y), line_start, line_end)
				prev_side = last_side.get(track_id)

				if prev_side is None:
					if current_side != 0:
						last_side[track_id] = current_side
				else:
					if current_side != 0 and prev_side != 0 and current_side != prev_side:
						if prev_side < 0 < current_side:
							total_in += 1
						elif prev_side > 0 > current_side:
							total_out += 1
						last_side[track_id] = current_side
					elif current_side != 0:
						last_side[track_id] = current_side

				last_y[track_id] = center_y

				cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
				cv2.circle(frame, (center_x, center_y), 3, (0, 0, 255), -1)
				cv2.putText(
					frame,
					f"ID {track_id}",
					(x1, max(0, y1 - 10)),
					cv2.FONT_HERSHEY_SIMPLEX,
					0.6,
					(255, 255, 255),
					2,
				)

		current_people = total_in - total_out

		# Draw overlay: line, counts, and help text.
		cv2.line(frame, line_start, line_end, (0, 255, 255), 2)
		cv2.putText(
			frame,
			f"IN: {total_in}",
			(10, 30),
			cv2.FONT_HERSHEY_SIMPLEX,
			0.8,
			(0, 255, 0),
			2,
		)
		cv2.putText(
			frame,
			f"OUT: {total_out}",
			(10, 60),
			cv2.FONT_HERSHEY_SIMPLEX,
			0.8,
			(0, 0, 255),
			2,
		)
		cv2.putText(
			frame,
			f"CURRENT: {current_people}",
			(10, 90),
			cv2.FONT_HERSHEY_SIMPLEX,
			0.8,
			(255, 255, 0),
			2,
		)
		if show_preview:
			cv2.putText(
				frame,
				"Press q to quit",
				(10, height - 10),
				cv2.FONT_HERSHEY_SIMPLEX,
				0.6,
				(255, 255, 255),
				2,
			)

		writer.write(frame)
		if show_preview:
			cv2.imshow("People Counting", frame)
			if cv2.waitKey(1) & 0xFF == ord("q"):
				break

	cap.release()
	writer.release()
	if show_preview:
		cv2.destroyAllWindows()

	current_people = total_in - total_out
	# Persist summary results for post-processing.
	result = {
		"total_in": total_in,
		"total_out": total_out,
		"current_people": current_people,
		"source": source,
		"output_video": output,
		"line_start": list(line_start),
		"line_end": list(line_end),
	}
	ensure_output_dir(result_json_path)
	with open(result_json_path, "w", encoding="utf-8") as f:
		json.dump(result, f, indent=2)

	return result


def main() -> None:
	args = parse_args()

	cap = cv2.VideoCapture(args.source)
	if not cap.isOpened():
		print(f"Error: cannot open video source: {args.source}")
		return

	width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
	height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
	cap.release()

	# Configure counting line: custom 2 points or default horizontal line.
	if args.line_points:
		x1, y1, x2, y2 = parse_line_points(args.line_points)
		line_start = (x1, y1)
		line_end = (x2, y2)
	else:
		line_y = int(height * args.line_position)
		line_start = (0, line_y)
		line_end = (width, line_y)

	result = run_counting(
		args.source,
		args.output,
		line_start,
		line_end,
		args.conf,
		args.tracker,
		show_preview=True,
	)

	print("Processing finished.")
	print(f"Total IN: {result['total_in']}")
	print(f"Total OUT: {result['total_out']}")
	print(f"Current people: {result['current_people']}")


if __name__ == "__main__":
	main()
