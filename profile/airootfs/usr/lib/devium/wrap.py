"""Rows that go on to the next line and grids with fewer columns when a window is narrow (tiled windows, tall screens)."""
from PyQt6.QtCore import QRect, QSize
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QWidget


class Row(QHBoxLayout):
    """A normal row while everything fits. When it doesn't, what is left goes on the next line."""

    def lines(self, width):
        """[[(item, x, width, height), ...], ...] for a row this wide, or None when it fits on one line."""
        left, _t, right, _b = self.getContentsMargins()
        room = width - left - right
        items = [i for i in (self.itemAt(n) for n in range(self.count())) if i.widget() is None and i.layout() or i.widget() is not None and not i.isEmpty()]
        gap = max(0, self.spacing())
        if sum(i.minimumSize().width() for i in items) + gap * (len(items) - 1) <= room or len(items) < 2:
            return None
        out, line, x = [], [], 0
        for i in items:
            w = min(max(i.sizeHint().width(), i.minimumSize().width()), room)
            if line and x + w > room:
                out.append(line)
                line, x = [], 0
            h = i.heightForWidth(w) if i.hasHeightForWidth() else i.sizeHint().height()
            line.append((i, x, w, max(h, i.minimumSize().height())))
            x += w + gap
        return out + [line]

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        lines = self.lines(width)
        if lines is None:
            return super().heightForWidth(width) if super().hasHeightForWidth() else super().sizeHint().height()
        _l, top, _r, bottom = self.getContentsMargins()
        return top + bottom + sum(max(i[3] for i in line) for line in lines) + max(0, self.spacing()) * (len(lines) - 1)

    def minimumSize(self):
        items = [self.itemAt(n) for n in range(self.count())]
        left, _t, right, _b = self.getContentsMargins()
        return QSize(max([i.minimumSize().width() for i in items] or [0]) + left + right, super().minimumSize().height())

    def setGeometry(self, r):
        lines = self.lines(r.width())
        if lines is None:
            return super().setGeometry(r)
        left, y, _r, _b = self.getContentsMargins()
        y += r.y()
        for line in lines:
            high = max(i[3] for i in line)
            for item, x, w, h in line:
                item.setGeometry(QRect(r.x() + left + x, y + (high - h) // 2, w, h))
            y += high + max(0, self.spacing())


class Columns(QWidget):
    """Widgets next to each other, in as many columns as fit. least: how wide each has to be."""

    def __init__(self, widgets=(), least=220, most=4, gap=8):
        super().__init__()
        self.widgets, self.least, self.most, self.cols = list(widgets), least, most, 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(gap)
        self.place(min(2, most))

    def add(self, w):
        self.widgets.append(w)
        self.place(self.cols, True)
        return w

    def place(self, cols, always=False):
        if cols == self.cols and not always:
            return
        self.cols = cols
        for w in self.widgets:
            self.grid.removeWidget(w)
        for c in range(self.most):
            self.grid.setColumnStretch(c, 1 if c < cols else 0)
        for n, w in enumerate(self.widgets):
            self.grid.addWidget(w, n // cols, n % cols)

    def minimumSizeHint(self):
        return QSize(max([w.minimumSizeHint().width() for w in self.widgets] or [0]), self.grid.minimumSize().height())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.place(max(1, min(self.most, (self.width() + self.grid.spacing()) // (self.least + self.grid.spacing()))))


class LongButton(QPushButton):
    """A button whose text goes on to the next line when there is no room for it (Qt's own buttons can't)."""

    def __init__(self, text="", least=200):
        super().__init__()
        self.least, self.words = least, ""
        self.setMinimumWidth(least)
        self.setText(text)

    def setText(self, text):
        self.words = text
        self.wrap()

    def wrap(self):
        icon = 0 if self.icon().isNull() else self.iconSize().width() + 8
        room, lines = max(self.width(), self.least) - 44 - icon, [""]
        for word in self.words.split():
            longer = (lines[-1] + " " + word).strip()
            if lines[-1] and self.fontMetrics().horizontalAdvance(longer) > room:
                lines.append(word)
            else:
                lines[-1] = longer
        if self.text() != "\n".join(lines):
            super().setText("\n".join(lines))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.wrap()
