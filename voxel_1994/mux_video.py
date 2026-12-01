"""
Mux the 288 rendered 3:4 PNG frames + synchronized 12.0s stereo WAV soundtrack
into a single high-quality H.264 + AAC MP4 using Blender 5.2's native Video Sequencer.
"""

import bpy
import os

FRAMES_DIR = r"D:\code\aimusic\voxel_1994\frames"
AUDIO_PATH = r"D:\code\aimusic\voxel_1994\soundtrack_12s.wav"
OUT_MP4 = r"D:\code\aimusic\1994_hebei_voxel_noir_12s.mp4"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 288
scene.render.fps = 24
scene.render.resolution_x = 720
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100

# Create Video Sequence Editor
scene.sequence_editor_create()
seq = scene.sequence_editor

# Blender 5.2 uses strips (or sequences in older builds)
strips = seq.strips if hasattr(seq, "strips") else seq.sequences

# Add 288-frame PNG sequence on Channel 1
img_files = sorted(f for f in os.listdir(FRAMES_DIR) if f.endswith(".png"))
print(f"Found {len(img_files)} PNG frames")
img_strip = strips.new_image(
    name="VoxelFrames",
    filepath=os.path.join(FRAMES_DIR, img_files[0]),
    channel=1,
    frame_start=1,
)
for fn in img_files[1:]:
    img_strip.elements.append(fn)

# Add synchronized 12.0s stereo WAV soundtrack on Channel 2
aud_strip = strips.new_sound(
    name="NoirSoundtrack",
    filepath=AUDIO_PATH,
    channel=2,
    frame_start=1,
)
aud_strip.volume = 1.0

# Configure FFmpeg MP4 (H.264 High Quality + AAC 256kbps 48kHz Stereo)
scene.render.use_sequencer = True
scene.render.filepath = OUT_MP4
if hasattr(scene.render.image_settings, "media_type"):
    try:
        scene.render.image_settings.media_type = "VIDEO"
    except Exception:
        pass
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.ffmpeg.audio_codec = "AAC"
scene.render.ffmpeg.audio_bitrate = 256
scene.render.ffmpeg.audio_mixrate = 48000
scene.render.ffmpeg.audio_channels = "STEREO"

# Preserve original rendered colors (avoid double AgX tone mapping in VSE!)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0

bpy.ops.render.render(animation=True)
print(f"MUXED FINAL MP4: {OUT_MP4} ({os.path.getsize(OUT_MP4)} bytes)")
