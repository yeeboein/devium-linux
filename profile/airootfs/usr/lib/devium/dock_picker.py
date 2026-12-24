"""The dock pictures in Devium Configure > Look and feel, and the "Make your own dock" window."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPushButton, QSlider, QVBoxLayout, QWidget)

import devium_dock as dd

COLUMNS = 3
WIDTH = 196


class Card(QWidget):
    def __init__(self, number, style, on_pick):
        super().__init__()
        self.style_ = style
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip(style["desc"])
        self.setAccessibleName(f"Dock {number}: {style['name']}. {style['desc']}")
        self.pick = lambda: on_pick(style["id"])
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 4)
        l.setSpacing(2)
        self.pic = QLabel()
        self.pic.setPixmap(dd.picture(style, WIDTH, 104))
        self.pic.setFixedSize(WIDTH + 8, 112)
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(self.pic)
        name = QLabel(f"<b>{number}</b>&nbsp; {style['name'].replace('<', '&lt;')}")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(name)

    def mousePressEvent(self, _e):
        self.pick()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.pick()
        else:
            super().keyPressEvent(e)

    def mark(self, on, accent):
        self.pic.setStyleSheet(f"border: 3px solid {accent if on else 'transparent'}; border-radius: 13px;")


class DockPicker(QWidget):
    """Every dock style as a picture. picked = the id of the chosen one; changed(style) is called on a new pick."""

    def __init__(self, picked, magnify=True, changed=None):
        super().__init__()
        self.picked, self.magnify, self.changed = picked, magnify, changed or (lambda s: None)
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(8)
        l.addLayout(self.grid)
        self.desc = QLabel()
        self.desc.setObjectName("subtitle")
        self.desc.setWordWrap(True)
        l.addWidget(self.desc)
        row = QHBoxLayout()
        make = QPushButton("Make your own…")
        make.clicked.connect(self.make)
        self.delete = QPushButton("Delete this one")
        self.delete.clicked.connect(self.remove)
        row.addWidget(make)
        row.addWidget(self.delete)
        row.addStretch(1)
        l.addLayout(row)
        self.cards = []
        self.fill()

    def style_now(self):
        return dd.find(self.picked) or dd.ORIGINAL

    def fill(self):
        for c in self.cards:
            self.grid.removeWidget(c)
            c.deleteLater()
        shown = [(i, s) for i, s in enumerate(dd.everything(), 1) if self.magnify or not s["magnify"]] + [(0, dd.ORIGINAL)]
        if self.picked not in [s["id"] for _, s in shown]:
            self.picked = "original"
        self.cards = [Card(i, s, self.choose) for i, s in shown]
        for i, c in enumerate(self.cards):
            self.grid.addWidget(c, i // COLUMNS, i % COLUMNS)
        self.show_pick()

    def show_pick(self):
        for c in self.cards:
            c.mark(c.style_["id"] == self.picked, dd.accent())
        s = self.style_now()
        text = f"{s['name']}: {s['desc'] or dd.LAYOUTS[s['layout']]}."
        if s["magnify"]:
            text += " Uses Linux Magnify (about 90 MB, and a bit more memory than the other docks)."
        self.desc.setText(text)
        self.delete.setVisible(s["id"].startswith("my-"))

    def choose(self, sid):
        self.picked = sid
        self.show_pick()
        self.changed(self.style_now())

    def make(self):
        d = MakeDock(self.style_now(), self.magnify, self)
        if d.exec():
            s = d.value()
            s["id"] = dd.new_id(s["name"])
            dd.save_mine(dd.mine() + [s])
            self.picked = s["id"]
            self.fill()
            self.changed(s)

    def remove(self):
        s = self.style_now()
        if QMessageBox.question(self, "Delete dock", f"Delete your dock \"{s['name']}\"?") != QMessageBox.StandardButton.Yes:
            return
        dd.save_mine([x for x in dd.mine() if x["id"] != s["id"]])
        self.picked = "dark-glass"
        self.fill()
        self.changed(self.style_now())


class MakeDock(QDialog):
    def __init__(self, start, magnify, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Make your own dock")
        l = QVBoxLayout(self)
        self.pic = QLabel()
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(self.pic)
        form = QFormLayout()
        form.setVerticalSpacing(10)
        self.name = QLineEdit("My dock")
        self.name.setMaxLength(30)
        self.colour, self.layout_ = QComboBox(), QComboBox()
        for k, v in dd.COLOURS.items():
            self.colour.addItem(v, k)
        for k, v in dd.LAYOUTS.items():
            self.layout_.addItem(v, k)
        self.colour.setCurrentIndex(max(0, self.colour.findData(start["colour"] or "dark")))
        self.layout_.setCurrentIndex(self.layout_.findData(start["layout"]))
        glass = start["glass"] if start["glass"] is not None else self.usual(start["colour"] or "dark")
        self.corners = self.slider(0, 100, start["corners"])
        self.glass = self.slider(0, 90, glass)
        self.size = self.slider(40, 96, start["size"] or 64)
        self.magnify = QCheckBox("Icons grow under the mouse")
        self.magnify.setChecked(magnify and start["magnify"])
        self.magnify.setVisible(magnify)
        for text, w in (("Name", self.name), ("Colour", self.colour), ("What's in it", self.layout_),
                        ("Round corners", self.corners), ("See-through", self.glass), ("Size", self.size), ("", self.magnify)):
            form.addRow(text, w)
        l.addLayout(form)
        row = QHBoxLayout()
        cancel, save = QPushButton("Cancel"), QPushButton("Save and use")
        save.setObjectName("primary")
        save.setDefault(True)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.accept)
        row.addStretch(1)
        row.addWidget(cancel)
        row.addWidget(save)
        l.addLayout(row)
        self.colour.currentIndexChanged.connect(lambda: self.glass.setValue(self.usual(self.colour.currentData())))
        for signal in (self.colour.currentIndexChanged, self.layout_.currentIndexChanged, self.corners.valueChanged,
                       self.glass.valueChanged, self.size.valueChanged, self.magnify.toggled):
            signal.connect(self.draw)
        self.draw()

    @staticmethod
    def usual(colour):
        return round(100 - dd.look({"colour": colour})["alpha"] * 100)

    @staticmethod
    def slider(low, high, value):
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(low, high)
        s.setValue(value)
        s.setMinimumWidth(300)
        return s

    def value(self):
        return dd.clean(dd.S("my-dock", self.name.text().strip() or "My dock", "Made by you", self.colour.currentData(),
                             self.corners.value(), self.layout_.currentData(), self.size.value(),
                             self.magnify.isChecked(), self.glass.value()))

    def draw(self, *_):
        self.pic.setPixmap(dd.picture(self.value(), 420, 170))
