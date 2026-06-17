#!/usr/bin/env python3

import argparse
import json
import math
import subprocess
from pathlib import Path


ANCHORS = {
    1: ("left", "top"),
    2: ("center", "top"),
    3: ("right", "top"),
    4: ("left", "center"),
    5: ("center", "center"),
    6: ("right", "center"),
    7: ("left", "bottom"),
    8: ("center", "bottom"),
    9: ("right", "bottom"),
}


def run_command(command):
    try:
        subprocess.run(command, check=True)
    except FileNotFoundError:
        raise RuntimeError(
            "No se encontró ffmpeg o ffprobe. Instala FFmpeg y agrégalo al PATH."
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"Error ejecutando comando: {' '.join(command)}") from exc


def get_video_info(video_path: Path):
    command = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,codec_name,r_frame_rate",
        "-of", "json",
        str(video_path),
    ]

    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
    )

    data = json.loads(result.stdout)

    if not data.get("streams"):
        raise RuntimeError("No se encontró stream de video en el archivo.")

    stream = data["streams"][0]

    return {
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "codec": stream.get("codec_name", "unknown"),
        "fps": stream.get("r_frame_rate", "unknown"),
    }


def parse_resolution(resolution: str):
    normalized = resolution.lower().replace(" ", "")

    if "x" not in normalized:
        raise ValueError("La resolución debe tener formato ANCHOxALTO, por ejemplo 1920x1080.")

    width_str, height_str = normalized.split("x", 1)

    width = int(width_str)
    height = int(height_str)

    if width <= 0 or height <= 0:
        raise ValueError("El ancho y alto deben ser mayores que cero.")

    if width % 2 != 0 or height % 2 != 0:
        raise ValueError(
            "Para máxima compatibilidad con MP4/H.264, usa dimensiones pares, "
            "por ejemplo 1080x1920 en vez de 1079x1919."
        )

    return width, height


def aspect_ratio(width: int, height: int):
    return width / height


def almost_same_ratio(w1, h1, w2, h2, tolerance=0.0005):
    return abs(aspect_ratio(w1, h1) - aspect_ratio(w2, h2)) <= tolerance


def crop_expression(anchor: int):
    horizontal, vertical = ANCHORS[anchor]

    if horizontal == "left":
        x = "0"
    elif horizontal == "center":
        x = "(iw-ow)/2"
    else:
        x = "iw-ow"

    if vertical == "top":
        y = "0"
    elif vertical == "center":
        y = "(ih-oh)/2"
    else:
        y = "ih-oh"

    return x, y


def build_filter(input_w, input_h, target_w, target_h, anchor):
    """
    Si el aspect ratio coincide, solo redimensiona.
    Si no coincide, escala para cubrir toda la resolución destino y luego hace crop.
    """

    if almost_same_ratio(input_w, input_h, target_w, target_h):
        return f"scale={target_w}:{target_h}:flags=lanczos"

    x, y = crop_expression(anchor)

    return (
        f"scale={target_w}:{target_h}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={target_w}:{target_h}:{x}:{y}"
    )


def make_output_path(video_path: Path, target_w: int, target_h: int):
    suffix = f"_resized{target_w}x{target_h}"
    return video_path.with_name(f"{video_path.stem}{suffix}{video_path.suffix}")


def resize_video(video_path: Path, target_w: int, target_h: int, anchor: int):
    if not video_path.exists():
        raise FileNotFoundError(f"No existe el archivo: {video_path}")

    if video_path.suffix.lower() != ".mp4":
        raise ValueError("Este script está pensado para archivos .mp4.")

    if anchor not in ANCHORS:
        raise ValueError("El indicador de recorte debe ser un número del 1 al 9.")

    info = get_video_info(video_path)

    input_w = info["width"]
    input_h = info["height"]

    output_path = make_output_path(video_path, target_w, target_h)

    video_filter = build_filter(
        input_w=input_w,
        input_h=input_h,
        target_w=target_w,
        target_h=target_h,
        anchor=anchor,
    )

    print("Archivo de entrada:", video_path)
    print("Resolución original:", f"{input_w}x{input_h}")
    print("Resolución destino:", f"{target_w}x{target_h}")
    print("Anchor de crop:", anchor)
    print("Filtro FFmpeg:", video_filter)
    print("Archivo de salida:", output_path)

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),

        # Filtro inteligente de scale/crop
        "-vf", video_filter,

        # H.264 altamente compatible con Windows Explorer y editores
        "-c:v", "libx264",
        "-crf", "14",
        "-preset", "slow",
        "-pix_fmt", "yuv420p",
        "-profile:v", "high",
        "-level", "4.2",
        
        # Video lossless con H.264.
        # Esto evita pérdida adicional por compresión, aunque cambiar resolución/crop
        # inevitablemente modifica los píxeles.
        #"-c:v", "libx264",
        
        #
        #"-crf", "0",
        #"-preset", "veryslow",

        # Mantiene audio sin recomprimir.
        "-c:a", "copy",

        # Mantiene metadata básica.
        "-map_metadata", "0",

        # Mejora compatibilidad del MP4.
        "-movflags", "+faststart",

        str(output_path),
    ]

    run_command(command)

    print()
    print("Listo.")
    print("Video generado:", output_path)


def main():
    parser = argparse.ArgumentParser(
        description="Redimensiona un MP4 de forma inteligente, con crop opcional basado en posiciones 1-9."
    )

    parser.add_argument(
        "video",
        help="Ruta del archivo MP4 de entrada."
    )

    parser.add_argument(
        "resolution",
        help="Resolución destino en formato ANCHOxALTO, por ejemplo 1920x1080."
    )

    parser.add_argument(
        "anchor",
        type=int,
        choices=range(1, 10),
        help=(
            "Parte a mantener si hay crop: "
            "1 sup-izq, 2 centro-arriba, 3 sup-der, "
            "4 izq-centro, 5 centro, 6 der-centro, "
            "7 inf-izq, 8 centro-abajo, 9 inf-der."
        )
    )

    args = parser.parse_args()

    video_path = Path(args.video).expanduser().resolve()
    target_w, target_h = parse_resolution(args.resolution)

    resize_video(
        video_path=video_path,
        target_w=target_w,
        target_h=target_h,
        anchor=args.anchor,
    )


if __name__ == "__main__":
    main()
