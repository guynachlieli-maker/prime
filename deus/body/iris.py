"""Draws the eye with the graphics card, into a picture that any window can show."""

from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage, QOffscreenSurface, QOpenGLContext, QSurfaceFormat, QVector2D
from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLShader, QOpenGLShaderProgram, QOpenGLVertexArrayObject

_CORNERS = """
attribute float corner;
void main() {
    float n = corner;
    gl_Position = vec4(n == 1.0 ? 3.0 : -1.0, n == 2.0 ? 3.0 : -1.0, 0.0, 1.0);
}
"""
_TRIANGLES = 0x0004


class Iris:
    """Raises RuntimeError when this computer cannot draw it."""

    def __init__(self, side: int):
        form = QSurfaceFormat()
        form.setVersion(2, 1)
        self.surface, self.context = QOffscreenSurface(), QOpenGLContext()
        self.surface.setFormat(form)
        self.surface.create()
        self.context.setFormat(form)
        if not self.context.create() or not self.context.makeCurrent(self.surface):
            raise RuntimeError("no OpenGL")
        self.program = QOpenGLShaderProgram()
        shader = (Path(__file__).resolve().parent / "iris.glsl").read_text(encoding="utf-8")
        for kind, source in ((QOpenGLShader.ShaderTypeBit.Vertex, _CORNERS), (QOpenGLShader.ShaderTypeBit.Fragment, shader)):
            if not self.program.addShaderFromSourceCode(kind, source):
                raise RuntimeError(self.program.log())
        self.program.bindAttributeLocation("corner", 0)
        if not self.program.link():
            raise RuntimeError(self.program.log())
        self.array = QOpenGLVertexArrayObject()
        self.array.create()
        self.calls = self.context.functions()
        self.about = str(self.calls.glGetString(0x1F01))
        self.resize(side)

    def resize(self, side: int) -> None:
        self.context.makeCurrent(self.surface)
        self.side, self.target = side, QOpenGLFramebufferObject(QSize(side, side))

    def draw(self, time: float, level: float = 0, lids: float = 1, pupil: float = 0.36, splash: float = 0, mood: float = 0,
             whirl: float = 0, look: tuple = (0, 0)) -> QImage:
        import numpy as np

        self.context.makeCurrent(self.surface)
        self.target.bind()
        self.calls.glViewport(0, 0, self.side, self.side)
        self.calls.glDisable(0x0BE2)  # No blending: the picture carries its own transparency.
        self.program.bind()
        for name, value in (("time", time), ("level", level), ("lids", lids), ("pupil", pupil), ("splash", splash),
                            ("mood", mood), ("whirl", whirl)):
            self.program.setUniformValue1f(self.program.uniformLocation(name), float(value))
        self.program.setUniformValue(self.program.uniformLocation("size"), QVector2D(self.side, self.side))
        self.program.setUniformValue(self.program.uniformLocation("look"), QVector2D(*look))
        corners = np.array([0, 1, 2], np.float32)
        self.program.enableAttributeArray(0)
        self.program.setAttributeArray(0, corners, 1)
        self.calls.glDrawArrays(_TRIANGLES, 0, 3)
        self.program.release()
        return self.target.toImage()
