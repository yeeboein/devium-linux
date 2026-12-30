// How docks and panels go away and come back (Devium Tools > Dock > Hiding). Works for every panel, KDE's own too.
"use strict";

var way = {};
var CURVES = {
    in: QEasingCurve.InCubic, out: QEasingCurve.OutCubic, both: QEasingCurve.InOutCubic, even: QEasingCurve.Linear, back: QEasingCurve.OutBack,
    bounce: QEasingCurve.OutBounce, elastic: QEasingCurve.OutElastic
};

function read() {
    way = {
        hide: String(effect.readConfig("Hide", "slide")), hideTime: animationTime(Number(effect.readConfig("HideTime", 250))), hideCurve: String(effect.readConfig("HideCurve", "in")),
        show: String(effect.readConfig("Show", "slide")), showTime: animationTime(Number(effect.readConfig("ShowTime", 300))), showCurve: String(effect.readConfig("ShowCurve", "out"))
    };
}

// the screen the dock is on. KWin says it in more than one way, depending on its version
function screenOf(w) {
    var ways = [function () { return w.screen.geometry; }, function () { return effects.clientArea(KWin.ScreenArea, w); }, function () { return effects.virtualScreenGeometry; }];
    for (var i = 0; i < ways.length; i++) {
        try { var s = ways[i](); if (s && s.width > 0 && s.height > 0) return s; } catch (e) { }
    }
    return {x: 0, y: 0, width: w.geometry.x + w.geometry.width, height: w.geometry.y + w.geometry.height};
}

// where it is when it is gone: moved by x and y, this big, this see-through
function gone(kind, w) {
    var g = w.geometry, s = screenOf(w);
    var side = {left: g.x - s.x, right: s.x + s.width - g.x - g.width, top: g.y - s.y, bottom: s.y + s.height - g.y - g.height};
    var upright = g.height > g.width;
    var edge = upright ? (side.left <= side.right ? "left" : "right") : (side.top < side.bottom ? "top" : "bottom");
    var dx = edge === "left" ? -1 : edge === "right" ? 1 : 0, dy = edge === "top" ? -1 : edge === "bottom" ? 1 : 0;
    var far = (upright ? g.width : g.height) + side[edge] + 4, half = (upright ? g.width : g.height) / 2 + side[edge];
    var to = {x: 0, y: 0, w: g.width, h: g.height, o: 1};
    var before = upright ? -(g.y - s.y + g.height) : -(g.x - s.x + g.width), after = upright ? s.y + s.height - g.y : s.x + s.width - g.x;
    switch (kind) {
    case "slide": to.x = dx * far; to.y = dy * far; break;
    case "slidefade": to.x = dx * far; to.y = dy * far; to.o = 0; break;
    case "drop": to.x = dx * far; to.y = dy * far; break;
    case "fade": to.o = 0; break;
    case "shrink": to.x = dx * half; to.y = dy * half; to.w = 1; to.h = 1; to.o = 0.3; break;
    case "zoom": to.w = g.width * 0.7; to.h = g.height * 0.7; to.o = 0; break;
    case "pop": to.w = g.width * 1.25; to.h = g.height * 1.25; to.o = 0; break;
    case "squash": to.x = dx * half; to.y = dy * half; if (upright) to.w = 1; else to.h = 1; break;
    case "curtain": if (upright) to.h = 1; else to.w = 1; break;
    case "stretch": to.x = dx * half; to.y = dy * half; to.w = upright ? 2 : g.width * 1.6; to.h = upright ? g.height * 1.6 : 2; to.o = 0.2; break;
    case "lift": to.x = -dx * far; to.y = -dy * far; to.o = 0; break;
    case "start": if (upright) to.y = before; else to.x = before; break;
    case "end": if (upright) to.y = after; else to.x = after; break;
    case "corner1": case "corner2":
        var last = kind === "corner2";
        to.x = (upright ? (edge === "right" ? s.x + s.width : s.x) : (last ? s.x + s.width : s.x)) - g.x - g.width / 2;
        to.y = (upright ? (last ? s.y + s.height : s.y) : (edge === "bottom" ? s.y + s.height : s.y)) - g.y - g.height / 2;
        to.w = g.width * 0.05; to.h = g.height * 0.05; to.o = 0.2;
        break;
    }
    return to;
}

function run(w, hides) {
    var kind = hides ? way.hide : way.show, time = hides ? way.hideTime : way.showTime;
    if (w.deviumDock) { cancel(w.deviumDock); delete w.deviumDock; }
    if (effects.hasActiveFullScreenEffect || kind === "none" || time <= 1) return;
    var g = w.geometry, far = gone(kind, w), here = {x: 0, y: 0, w: g.width, h: g.height, o: 1};
    var from = hides ? here : far, to = hides ? far : here;
    var curve = kind === "drop" && hides ? QEasingCurve.InBack : CURVES[hides ? way.hideCurve : way.showCurve];
    var parts = [];
    if (far.x !== 0 || far.y !== 0) parts.push({type: Effect.Translation, from: {value1: from.x, value2: from.y}, to: {value1: to.x, value2: to.y}});
    if (far.w !== g.width || far.h !== g.height) parts.push({type: Effect.Size, from: {value1: from.w, value2: from.h}, to: {value1: to.w, value2: to.h}});
    if (far.o !== 1) parts.push({type: Effect.Opacity, from: from.o, to: to.o});
    w.setData(Effect.WindowForceBlurRole, true);
    w.deviumDock = animate({window: w, duration: time, curve: curve === undefined ? QEasingCurve.OutCubic : curve, keepAlive: false, animations: parts});
}

function watch(w) {
    if (!w || !w.dock || w.deviumWatched) return;
    w.deviumWatched = true;
    var was = w.visible;
    w.windowHiddenChanged.connect(function () {
        if (w.visible === was) return;
        was = w.visible;
        if (!w.onCurrentDesktop || !w.onCurrentActivity) return;
        try { run(w, !was); } catch (e) { print("devium-dock-hide can't move it: " + e); }
    });
}

read();
effect.configChanged.connect(read);
effect.animationEnded.connect(function (w) { if (w && w.deviumDock) { delete w.deviumDock; w.setData(Effect.WindowForceBlurRole, null); } });
effects.windowAdded.connect(watch);
effects.stackingOrder.forEach(watch);
