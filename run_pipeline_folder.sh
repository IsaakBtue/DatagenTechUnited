#!/usr/bin/env bash
set -euo pipefail

# Wrapper to run the pipeline on all videos in a directory
# Usage: run_pipeline_folder.sh --dir <videos_dir> [--robot NAME] [--output-dir DIR] [--no-skip-vo] [--no-video] [--force]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

DIR=""
ROBOT="booster_t1"
OUTPUT_DIR="outputs"
SKIP_VO=true
RECORD_VIDEO=true
FORCE=false

print_usage() {
    echo "Usage: $0 --dir <videos_dir> [--robot NAME] [--output-dir DIR] [--no-skip-vo] [--no-video] [--force]"
}

if [ "$#" -eq 0 ]; then
    print_usage
    exit 1
fi

while [[ $# -gt 0 ]]; do
    case $1 in
        --dir)
            DIR="$2"
            shift 2
            ;;
        --robot)
            ROBOT="$2"
            shift 2
            ;;
        --output-dir)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --no-skip-vo)
            SKIP_VO=false
            shift
            ;;
        --no-video)
            RECORD_VIDEO=false
            shift
            ;;
        --force)
            FORCE=true
            shift
            ;;
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            print_usage
            exit 1
            ;;
    esac
done

if [ -z "$DIR" ]; then
    echo "Error: --dir is required"
    print_usage
    exit 1
fi

if [ ! -d "$DIR" ]; then
    echo "Error: Directory not found: $DIR"
    exit 1
fi

ARGS=(--robot "$ROBOT" --output-dir "$OUTPUT_DIR")
if [ "$SKIP_VO" = false ]; then
    ARGS+=(--no-skip-vo)
fi
if [ "$RECORD_VIDEO" = false ]; then
    ARGS+=(--no-video)
fi
if [ "$FORCE" = true ]; then
    ARGS+=(--force)
fi

echo "Processing videos in: $DIR"
echo "Robot: $ROBOT | Output dir: $OUTPUT_DIR | Skip VO: $SKIP_VO | Record video: $RECORD_VIDEO"

# Find common video extensions; process top-level files only
find "$DIR" -maxdepth 1 -type f \( -iname '*.mp4' -o -iname '*.mov' -o -iname '*.mkv' -o -iname '*.avi' \) -print0 | while IFS= read -r -d '' video; do
    echo "----------------------------------------------------"
    echo "Processing: $video"
    # Call the existing per-video pipeline script. Use bash to avoid requiring exec bit.
    if ! bash "$SCRIPT_DIR/run_pipeline.sh" --video "$video" "${ARGS[@]}" </dev/null; then
        echo "[ERROR] Pipeline failed for: $video" >&2
        # continue to next file
    else
        echo "[OK] Completed: $video"
    fi
done

echo "All done. Check outputs in: $SCRIPT_DIR/$OUTPUT_DIR"
