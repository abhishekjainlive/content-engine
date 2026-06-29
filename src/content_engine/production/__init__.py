"""Production stage — turns an approved Script + locked brand into a rendered video.

Rendering hides behind the VideoRenderer seam (platform-agnostic, §5.6); the Remotion engine
lives in the sibling `video/` Node subproject and is invoked via subprocess.
"""
