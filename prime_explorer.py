
"""
Prime Number Line Explorer
━━━━━━━━━━━━━━━━━━━━━━━━━
• Miller-Rabin primality test (deterministic for n < 3.3 × 10²⁴)
• Primes: gold  |  Twin primes: red  |  Composites: dark grey
• Click Δ gap label to jump straight to the next prime
• Mouse-wheel or ← → to scroll; Page Up/Down to skip 10
"""

import tkinter as tk
from tkinter import messagebox
import math

# ── Palette (dark mode) ────────────────────────────────────────────────────────
BG        = "#0d1117"
FG        = "#c9d1d9"

PRIME_BG  = "#2d2200"          # dark gold
PRIME_FG  = "#ffd700"          # bright gold
PRIME_BD  = "#b8860b"

TWIN_BG   = "#2d0000"          # dark red
TWIN_FG   = "#ff6b6b"          # bright red
TWIN_BD   = "#c0392b"

COMP_BG   = "#161b22"          # nearly-black
COMP_FG   = "#6e7681"
COMP_BD   = "#30363d"

GAP_FG    = "#58a6ff"          # blue  — gap labels below primes
TWN_LBL   = "#ff9a9a"          # light red — twin-dist label
CENT_HL   = "#ffffff"          # white border on centre cell
ACCENT    = "#1f6feb"
INPUT_BG  = "#21262d"
STATUS_BG = "#161b22"
SEP       = "#30363d"

# ── Miller-Rabin (12-witness set covers n < 3.3 × 10²⁴) ──────────────────────
_WITNESSES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]

def is_prime(n: int) -> bool:
    if n < 2:  return False
    if n < 4:  return True
    if not n & 1 or not n % 3: return False
    for w in _WITNESSES:
        if n == w:   return True
        if n % w == 0: return False
    # write n-1 = 2^r · d
    r, d = 0, n - 1
    while not d & 1:
        r += 1; d >>= 1
    for a in _WITNESSES:
        if a >= n: continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1: continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1: break
        else:
            return False
    return True

def next_prime(n: int) -> int:
    c = n + 1
    if c <= 2: return 2
    if not c & 1: c += 1
    while not is_prime(c): c += 2
    return c

def prev_prime(n: int):
    c = n - 1
    if c < 2:  return None
    if c == 2: return 2
    if not c & 1: c -= 1
    while c >= 2:
        if is_prime(c): return c
        c -= 2
    return None

def is_twin(n: int) -> bool:
    return is_prime(n) and (is_prime(n - 2) or is_prime(n + 2))

def prime_gap(p: int) -> int:
    return next_prime(p) - p

def next_twin_pair(n: int):
    c = max(3, n + 1)
    if not c & 1: c += 1
    while True:
        if is_prime(c) and is_prime(c + 2): return (c, c + 2)
        c += 2

def prev_twin_pair(n: int):
    c = n - 1
    if not c & 1: c -= 1
    while c >= 3:
        if is_prime(c) and is_prime(c + 2): return (c, c + 2)
        c -= 2
    return None

def safe_eval(expr: str) -> int:
    """Evaluate a safe math expression and return an integer."""
    s = expr.strip().replace('^', '**')
    ns = {
        '__builtins__': {},
        'sqrt': math.sqrt, 'log': math.log, 'log2': math.log2,
        'log10': math.log10, 'abs': abs, 'floor': math.floor,
        'ceil': math.ceil, 'round': round,
        'pi': math.pi, 'e': math.e,
    }
    result = eval(compile(s, '<input>', 'eval'), ns)  # nosec
    if not isinstance(result, (int, float)):
        raise ValueError("Result is not numeric")
    if math.isinf(result) or math.isnan(result):
        raise ValueError("Result is not finite")
    return max(1, int(result))


# ── Main App ──────────────────────────────────────────────────────────────────
class App(tk.Tk):
    CW = 90    # cell width  (px)
    CH = 66    # cell height (px)
    GP = 18    # gap-label zone height below cells

    def __init__(self):
        super().__init__()
        self.title("⬡  Prime Number Line Explorer")
        self.geometry("1380x600")
        self.configure(bg=BG)
        self.minsize(700, 420)

        self._center = 2
        self.primes_only = tk.BooleanVar(value=False)
        self.twins_only  = tk.BooleanVar(value=False)
        self._after_id   = None
        self._gap_items  = {}   # canvas-tag → prime n

        self._build_ui()

        self.bind("<Configure>",    lambda _: self._schedule_redraw())
        self.bind("<Left>",         lambda _: self._shift(-1))
        self.bind("<Right>",        lambda _: self._shift(1))
        self.bind("<Prior>",        lambda _: self._shift(-10))
        self.bind("<Next>",         lambda _: self._shift(10))
        self.bind("<Home>",         lambda _: self._jump(1))

        self.after(120, self.redraw)

    # ── UI construction ───────────────────────────────────────────────────────

    def _mk_btn(self, parent, text, cmd, fg=FG, bg=INPUT_BG, **kw):
        return tk.Button(
            parent, text=text, command=cmd,
            bg=bg, fg=fg, font=("Consolas", 10),
            relief='flat', bd=0,
            activebackground=ACCENT, activeforeground='white',
            padx=9, pady=4, cursor='hand2', **kw
        )

    def _mk_lbl(self, parent, text, fg=FG, **kw):
        return tk.Label(parent, text=text, bg=BG, fg=fg,
                        font=("Consolas", 10), **kw)

    def _mk_entry(self, parent, var, width=14, **kw):
        return tk.Entry(
            parent, textvariable=var, bg=INPUT_BG, fg=FG,
            insertbackground=FG, font=("Consolas", 10),
            width=width, relief='flat', bd=3, **kw
        )

    def _build_ui(self):
        pad = dict(padx=4, pady=0)

        # ── Row 1: title · jump · skip · prime nav · twin nav ─────────────
        r1 = tk.Frame(self, bg=BG, pady=6)
        r1.pack(fill='x', padx=12)

        tk.Label(r1, text="⬡ Prime Explorer", font=("Consolas", 15, "bold"),
                 bg=BG, fg=PRIME_FG).pack(side='left', padx=(0, 18))

        # Jump
        self._mk_lbl(r1, "Jump:").pack(side='left')
        self.v_jump = tk.StringVar()
        e = self._mk_entry(r1, self.v_jump, 16)
        e.pack(side='left', **pad)
        e.bind("<Return>", lambda _: self._do_jump())
        self._mk_btn(r1, "Go ▸", self._do_jump,
                     bg=ACCENT, fg='white').pack(side='left', padx=2)

        tk.Frame(r1, bg=SEP, width=1, height=28).pack(side='left', padx=10, fill='y')

        # Skip
        self._mk_lbl(r1, "Skip ±:").pack(side='left')
        self.v_skip = tk.StringVar(value="10")
        es = self._mk_entry(r1, self.v_skip, 12)
        es.pack(side='left', **pad)
        es.bind("<Return>", lambda _: self._skip_fwd())
        self._mk_btn(r1, "◀◀ Back", lambda: self._skip_by(-1)).pack(side='left', padx=2)
        self._mk_btn(r1, "Fwd ▶▶",  lambda: self._skip_by(1)).pack(side='left')

        tk.Frame(r1, bg=SEP, width=1, height=28).pack(side='left', padx=10, fill='y')

        # Prime nav
        self._mk_btn(r1, "◀ Prev Prime", self._prev_prime,
                     fg=PRIME_FG).pack(side='left', padx=2)
        self._mk_btn(r1, "Next Prime ▶", self._next_prime,
                     fg=PRIME_FG).pack(side='left')

        tk.Frame(r1, bg=SEP, width=1, height=28).pack(side='left', padx=10, fill='y')

        # Twin nav
        self._mk_btn(r1, "◀ Prev Twin", self._prev_twin,
                     fg=TWIN_FG).pack(side='left', padx=2)
        self._mk_btn(r1, "Next Twin ▶", self._next_twin,
                     fg=TWIN_FG).pack(side='left')

        # ── Row 2: toggles · range analysis · legend ──────────────────────
        r2 = tk.Frame(self, bg=BG, pady=2)
        r2.pack(fill='x', padx=12)

        ck_kw = dict(bg=BG, font=("Consolas", 10),
                     activebackground=BG, relief='flat', cursor='hand2', bd=0)

        tk.Checkbutton(r2, text=" Primes Only",
                       variable=self.primes_only,
                       command=self._toggle_primes,
                       fg=PRIME_FG, selectcolor=PRIME_BG, **ck_kw
                       ).pack(side='left', padx=4)
        tk.Checkbutton(r2, text=" Twin Primes Only",
                       variable=self.twins_only,
                       command=self._toggle_twins,
                       fg=TWIN_FG, selectcolor=TWIN_BG, **ck_kw
                       ).pack(side='left', padx=4)

        tk.Frame(r2, bg=SEP, width=1, height=24).pack(side='left', padx=10, fill='y')

        self._mk_lbl(r2, "Range A:").pack(side='left')
        self.v_ra = tk.StringVar()
        self._mk_entry(r2, self.v_ra, 10).pack(side='left', **pad)
        self._mk_lbl(r2, "B:").pack(side='left')
        self.v_rb = tk.StringVar()
        self._mk_entry(r2, self.v_rb, 10).pack(side='left', **pad)
        self._mk_btn(r2, "Count Primes",     self._count_primes,
                     fg=PRIME_FG).pack(side='left', padx=4)
        self._mk_btn(r2, "List Twin Primes", self._list_twins,
                     fg=TWIN_FG).pack(side='left')

        # Legend (right-aligned)
        for col, txt in [(TWIN_FG, "■ Twin"), (PRIME_FG, "■ Prime"),
                         (COMP_FG, "□ Composite"), (GAP_FG, "Δ = gap (click to jump)")]:
            tk.Label(r2, text=txt, bg=BG, fg=col,
                     font=("Consolas", 9)).pack(side='right', padx=5)

        # ── Canvas ────────────────────────────────────────────────────────
        self.cv = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.cv.pack(fill='both', expand=True, padx=12, pady=(6, 0))
        self.cv.bind("<Button-1>",   self._on_click)
        self.cv.bind("<MouseWheel>", self._on_wheel)
        self.cv.bind("<Button-4>",   lambda _: self._shift(-3))   # Linux
        self.cv.bind("<Button-5>",   lambda _: self._shift(3))

        # ── Status bar ────────────────────────────────────────────────────
        self.v_status = tk.StringVar(value="")
        tk.Label(self, textvariable=self.v_status,
                 bg=STATUS_BG, fg=FG,
                 font=("Consolas", 10), anchor='w',
                 padx=12, pady=5).pack(fill='x')

    # ── Toggles ───────────────────────────────────────────────────────────────

    def _toggle_primes(self):
        if self.primes_only.get():
            self.twins_only.set(False)
        self.redraw()

    def _toggle_twins(self):
        if self.twins_only.get():
            self.primes_only.set(False)
        self.redraw()

    # ── Number list for current view ──────────────────────────────────────────

    def _visible_nums(self, W: int) -> list:
        half = W // (2 * self.CW) + 3
        c = self._center

        if self.twins_only.get():
            before, after = [], []
            p = prev_twin_pair(c + 1)
            for _ in range(half + 3):
                if p is None: break
                before.extend([p[0], p[1]])
                p = prev_twin_pair(p[0])
            before.reverse()
            p = next_twin_pair(c - 1)
            for _ in range(half + 3):
                after.extend([p[0], p[1]])
                p = next_twin_pair(p[1])
            return sorted(set(before + after))

        if self.primes_only.get():
            before, after = [], []
            p = (c if is_prime(c) else None) or prev_prime(c + 1)
            while p and len(before) < half + 3:
                before.append(p)
                p = prev_prime(p)
            before.reverse()
            p = c if is_prime(c) else next_prime(c - 1)
            for _ in range(half + 3):
                after.append(p)
                p = next_prime(p)
            return sorted(set(before + after))

        return list(range(max(1, c - half), c + half + 2))

    # ── Draw ──────────────────────────────────────────────────────────────────

    def _schedule_redraw(self):
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(50, self.redraw)

    def redraw(self):
        cv  = self.cv
        W   = cv.winfo_width()  or 1200
        H   = cv.winfo_height() or 300
        cv.delete("all")
        if W < 20 or H < 20:
            return

        nums   = self._visible_nums(W)
        c      = self._center
        half_c = W // (2 * self.CW)

        mid   = H // 2
        y_top = mid - self.CH // 2
        y_bot = mid + self.CH // 2
        y_gap = y_bot + 12          # gap label below cell

        cx_px = W // 2

        # Compute x-origin for each number
        if self.primes_only.get() or self.twins_only.get():
            ci    = next((i for i, v in enumerate(nums) if v >= c), len(nums) // 2)
            start = max(0, ci - half_c)
            vis   = nums[start: start + half_c * 2 + 2]
            ox    = cx_px - half_c * self.CW
            positions = {v: ox + i * self.CW for i, v in enumerate(vis)}
        else:
            positions = {n: cx_px + (n - c) * self.CW for n in nums}

        # Axis line
        cv.create_line(0, mid, W, mid, fill=SEP, width=1)

        self._gap_items = {}

        for n, x0 in positions.items():
            xmid = x0 + self.CW // 2
            prime = is_prime(n)
            twin  = prime and is_twin(n)

            if twin:
                bg, fg_c, bd = TWIN_BG, TWIN_FG, TWIN_BD
                bw = 2
            elif prime:
                bg, fg_c, bd = PRIME_BG, PRIME_FG, PRIME_BD
                bw = 2
            else:
                bg, fg_c, bd = COMP_BG, COMP_FG, COMP_BD
                bw = 1

            # Cell rectangle
            cv.create_rectangle(x0 + 1, y_top + 1,
                                 x0 + self.CW - 1, y_bot - 1,
                                 fill=bg, outline=bd, width=bw)

            # Number text
            s = str(n)
            fsz = 14 if len(s) <= 5 else 11 if len(s) <= 9 else 8
            cv.create_text(xmid, mid - 2,
                           text=s,
                           font=("Consolas", fsz, "bold" if prime else "normal"),
                           fill=fg_c)

            # Gap label (clickable)
            if prime:
                g   = prime_gap(n)
                tag = f"gap_{n}"
                cv.create_text(xmid, y_gap,
                               text=f"Δ{g}",
                               font=("Consolas", 9, "bold"),
                               fill=GAP_FG, tags=(tag,))
                self._gap_items[tag] = n

            # White border on centre cell
            if n == c:
                cv.create_rectangle(x0 + 2, y_top + 2,
                                    x0 + self.CW - 2, y_bot - 2,
                                    fill='', outline=CENT_HL, width=2)

            # Connect twin pair with a small bracket above
            if prime and is_prime(n + 2) and is_twin(n) and is_twin(n + 2):
                # draw a small bracket over the pair (n, n+2) only if both visible
                x_right = x0 + 2 * self.CW - 1
                bk_y    = y_top - 4
                cv.create_line(x0 + 1, bk_y, x_right, bk_y,
                               fill=TWIN_BD, width=2)

        # Bind cursor + click for every gap label (works on all Tk versions)
        for tag, prime_n in self._gap_items.items():
            cv.tag_bind(tag, "<Enter>",
                        lambda _e: cv.config(cursor="hand2"))
            cv.tag_bind(tag, "<Leave>",
                        lambda _e: cv.config(cursor=""))
            cv.tag_bind(tag, "<Button-1>",
                        lambda _e, p=prime_n: self._jump(next_prime(p)))

        self._update_status(c)

    # ── Status bar ────────────────────────────────────────────────────────────

    def _update_status(self, n: int):
        parts = [f"  Pos: {n:,}"]
        if is_prime(n):
            tag = "✦ TWIN PRIME" if is_twin(n) else "● PRIME"
            g   = prime_gap(n)
            parts.append(tag)
            parts.append(f"Next prime: {n+g:,}  (gap={g})")
        else:
            np = next_prime(n)
            pp = prev_prime(n)
            pp_str = f"{pp:,} (−{n-pp})" if pp else "—"
            parts.append("◌ Composite")
            parts.append(f"Next prime: {np:,} (+{np-n})")
            parts.append(f"Prev prime: {pp_str}")

        pair = next_twin_pair(n)
        dist = pair[0] - n
        parts.append(f"Next twin pair: ({pair[0]:,}, {pair[1]:,})  +{dist:,} away")

        self.v_status.set("   │   ".join(parts))

    # ── Canvas events ─────────────────────────────────────────────────────────

    def _on_click(self, ev):
        """Gap-label clicks are handled by tag_bind; this catches any missed hits."""
        hits = self.cv.find_overlapping(ev.x - 6, ev.y - 6, ev.x + 6, ev.y + 6)
        for item in hits:
            for tag in self.cv.gettags(item):
                if tag in self._gap_items:
                    self._jump(next_prime(self._gap_items[tag]))
                    return

    def _on_wheel(self, ev):
        direction = -3 if (ev.delta > 0) else 3
        self._shift(direction)

    # ── Navigation helpers ────────────────────────────────────────────────────

    def _shift(self, delta: int):
        self._jump(self._center + delta)

    def _jump(self, n: int):
        self._center = max(1, int(n))
        self.redraw()

    def _do_jump(self):
        txt = self.v_jump.get().strip()
        if not txt:
            return
        try:
            self._jump(safe_eval(txt))
        except Exception as ex:
            messagebox.showerror("Expression Error", str(ex), parent=self)

    def _skip_fwd(self):
        self._skip_by(1)

    def _skip_by(self, sign: int):
        txt = self.v_skip.get().strip()
        if not txt:
            return
        try:
            delta = safe_eval(txt) * sign
            self._jump(self._center + delta)
        except Exception as ex:
            messagebox.showerror("Expression Error", str(ex), parent=self)

    def _next_prime(self): self._jump(next_prime(self._center))
    def _prev_prime(self):
        p = prev_prime(self._center)
        if p: self._jump(p)

    def _next_twin(self): self._jump(next_twin_pair(self._center)[0])
    def _prev_twin(self):
        p = prev_twin_pair(self._center)
        if p: self._jump(p[0])

    # ── Range analysis ────────────────────────────────────────────────────────

    def _parse_range(self):
        a = safe_eval(self.v_ra.get())
        b = safe_eval(self.v_rb.get())
        return (a, b) if a <= b else (b, a)

    def _count_primes(self):
        try:
            a, b = self._parse_range()
        except Exception as ex:
            messagebox.showerror("Error", str(ex), parent=self); return

        span = b - a
        limit = 2_000_000
        if span > limit:
            if not messagebox.askyesno(
                    "Large range",
                    f"Range is {span:,} numbers (limit recommended: {limit:,}).\n"
                    "This may take several seconds. Continue?",
                    parent=self):
                return

        count = sum(1 for k in range(max(2, a), b + 1) if is_prime(k))
        messagebox.showinfo(
            "Prime Count",
            f"Primes between {a:,} and {b:,}:\n\n  {count:,}",
            parent=self)

    def _list_twins(self):
        try:
            a, b = self._parse_range()
        except Exception as ex:
            messagebox.showerror("Error", str(ex), parent=self); return

        span = b - a
        limit = 500_000
        if span > limit:
            if not messagebox.askyesno(
                    "Large range",
                    f"Range is {span:,} numbers (limit recommended: {limit:,}).\n"
                    "Continue?",
                    parent=self):
                return

        pairs = [
            (k, k + 2)
            for k in range(max(3, a), b)
            if is_prime(k) and is_prime(k + 2) and k + 2 <= b
        ]

        if not pairs:
            messagebox.showinfo(
                "Twin Primes",
                f"No twin prime pairs found between {a:,} and {b:,}.",
                parent=self)
            return

        shown = pairs[:40]
        extra = f"\n  … and {len(pairs)-40:,} more." if len(pairs) > 40 else ""
        body  = "\n".join(f"  ({p:,}, {q:,})" for p, q in shown) + extra
        messagebox.showinfo(
            "Twin Primes in Range",
            f"Found {len(pairs):,} twin prime pair(s) between {a:,} and {b:,}:\n\n" + body,
            parent=self)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()
