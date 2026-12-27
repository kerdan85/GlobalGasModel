# -*- coding: utf-8 -*-
"""
_nature_style.py -- shared Nature-portfolio-like matplotlib styling.

Import and call apply_nature_style() at the top of a plotting script, and use
panel_label(ax, "a") for multi-panel letters. Figures should carry NO on-plot
title (the LaTeX caption is the title, per Nature convention).

Design targets: Helvetica/Arial sans-serif (falls back to DejaVu Sans if Arial
is not installed), ~7 pt base type, thin spines, outward ticks, light grid,
no top/right spines. Column widths: single ~3.5 in, double ~7.2 in.
"""
import os
import matplotlib as mpl

SINGLE_COL = 3.50   # inches (~89 mm)
DOUBLE_COL = 7.20   # inches (~183 mm)

# restrained, colour-blind-aware palette
PALETTE = ["#2166ac", "#b2182b", "#1b7f72", "#c7901f", "#6a51a3", "#808080"]


_PATCHED = False


def _install_savefig_retry():
    """Write figures to a fast LOCAL temp file, then copy into the (possibly
    OneDrive-synced) destination with retries. OneDrive intermittently times
    out on direct chunked writes; a local-write-then-copy with retry is robust.
    """
    global _PATCHED
    if _PATCHED:
        return
    import tempfile, shutil, time
    import matplotlib.figure as _mfig
    _orig = _mfig.Figure.savefig

    def _safe(self, fname, *a, **k):
        if not isinstance(fname, (str, bytes, os.PathLike)):
            return _orig(self, fname, *a, **k)
        fn = os.fspath(fname)
        ext = os.path.splitext(fn)[1].lower()
        if ext not in (".png", ".pdf", ".svg", ".jpg", ".jpeg", ".tif", ".tiff"):
            return _orig(self, fname, *a, **k)
        fd, tmp = tempfile.mkstemp(suffix=ext)
        os.close(fd)
        try:
            _orig(self, tmp, *a, **k)            # fast local write (no OneDrive)
            err = None
            for _ in range(8):                   # copy into place, retry on stall
                try:
                    shutil.copyfile(tmp, fn)
                    err = None
                    break
                except OSError as e:
                    err = e
                    time.sleep(2.0)
                    try:
                        if os.path.exists(fn):
                            os.remove(fn)
                    except OSError:
                        pass
            if err is not None:
                raise err
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

    _mfig.Figure.savefig = _safe
    _PATCHED = True


def apply_nature_style():
    _install_savefig_retry()
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "Helvetica Neue",
                             "Nimbus Sans", "DejaVu Sans"],
        "font.size": 7,
        "axes.titlesize": 7,
        "axes.labelsize": 7,
        "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5,
        "legend.fontsize": 6.5,
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#222222",
        "axes.labelcolor": "#222222",
        "text.color": "#222222",
        "xtick.color": "#222222",
        "ytick.color": "#222222",
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 2.5,
        "ytick.major.size": 2.5,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "lines.linewidth": 1.4,
        "legend.frameon": False,
        "grid.color": "#dddddd",
        "grid.linewidth": 0.5,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
    })


def panel_label(ax, letter, x=-0.14, y=1.04):
    """Bold lowercase panel letter at the top-left, Nature style."""
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=8,
            fontweight="bold", va="bottom", ha="left")
