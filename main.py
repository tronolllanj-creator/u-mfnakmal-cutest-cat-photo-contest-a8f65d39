# cutest-cat-photo-contest: a procedurally drawn cute cat, 1024x1024 PNG.
import struct
import zlib
import math

# Warm soft color palette (RGB tuples)
COLOR_BG_TOP = (250, 243, 235)
COLOR_BG_BOT = (235, 218, 201)
COLOR_TERRACOTTA = (219, 112, 84)
COLOR_ROSE = (226, 150, 142)
COLOR_MUSTARD = (229, 184, 107)
COLOR_SAGE = (143, 163, 143)
COLOR_DEEP_BLUE = (74, 98, 116)
COLOR_CREAM = (255, 252, 248)
COLOR_BROWN = (92, 70, 56)

def lerp(a, b, t):
    return a + (b - a) * t

def lerp_color(c0, c1, t):
    return (
        int(round(lerp(c0[0], c1[0], t))),
        int(round(lerp(c0[1], c1[1], t))),
        int(round(lerp(c0[2], c1[2], t)))
    )

class FB:
    def __init__(self, width=1024, height=1024):
        self.width = width
        self.height = height
        self.buf = bytearray(width * height * 3)

    def set(self, x, y, c):
        if 0 <= x < self.width and 0 <= y < self.height:
            idx = (y * self.width + x) * 3
            self.buf[idx] = c[0]
            self.buf[idx+1] = c[1]
            self.buf[idx+2] = c[2]

    def hline(self, x0, x1, y, c):
        if y < 0 or y >= self.height:
            return
        x_start = max(0, min(x0, x1))
        x_end = min(self.width - 1, max(x0, x1))
        if x_start > x_end:
            return
        row_offset = y * self.width * 3
        r, g, b = c
        for x in range(x_start, x_end + 1):
            idx = row_offset + x * 3
            self.buf[idx] = r
            self.buf[idx+1] = g
            self.buf[idx+2] = b

    def rect(self, x0, y0, x1, y1, c):
        ymin = max(0, min(y0, y1))
        ymax = min(self.height - 1, max(y0, y1))
        for y in range(ymin, ymax + 1):
            self.hline(x0, x1, y, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        # Bresenham line with square brush of side w
        hw = w // 2
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        
        cx, cy = x0, y0
        while True:
            if w == 1:
                self.set(cx, cy, c)
            else:
                self.rect(cx - hw, cy - hw, cx - hw + w - 1, cy - hw + w - 1, c)
            if cx == x1 and cy == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                cx += sx
            if e2 < dx:
                err += dx
                cy += sy

    def circle(self, cx, cy, r, c):
        # Filled circle via scanlines
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx_sq = r2 - dy * dy
            if dx_sq >= 0:
                dx = int(math.isqrt(dx_sq))
                self.hline(cx - dx, cx + dx, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        # Filled ellipse via scanlines
        if rx <= 0 or ry <= 0:
            return
        rx2 = rx * rx
        ry2 = ry * ry
        for y in range(cy - ry, cy + ry + 1):
            dy = y - cy
            # (dy^2 / ry^2) + (dx^2 / rx^2) <= 1 => dx^2 <= rx^2 * (1 - dy^2 / ry^2)
            val = rx2 * (1.0 - (dy * dy) / float(ry2))
            if val >= 0:
                dx = int(math.isqrt(int(val)))
                self.hline(cx - dx, cx + dx, y, c)

    def poly(self, points, c):
        if not points:
            return
        min_y = min(p[1] for p in points)
        max_y = max(p[1] for p in points)
        ymin = max(0, min_y)
        ymax = min(self.height - 1, max_y)
        
        n = len(points)
        for y in range(ymin, ymax + 1):
            nodes = []
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi < y and yj >= y) or (yj < y and yi >= y):
                    if yi != yj:
                        x_intersect = xi + (y - yi) * (xj - xi) / float(yj - yi)
                        nodes.append(x_intersect)
                j = i
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                x_start = int(round(nodes[i]))
                x_end = int(round(nodes[i+1]))
                self.hline(x_start, x_end, y, c)

    def arc(self, cx, cy, r, a0, a1, c, w=1):
        steps = max(10, int(r * abs(a1 - a0) * 2))
        prev_x = None
        prev_y = None
        for i in range(steps + 1):
            t = i / float(steps)
            angle = lerp(a0, a1, t)
            x = int(round(cx + r * math.cos(angle)))
            y = int(round(cy + r * math.sin(angle)))
            if prev_x is not None:
                self.line(prev_x, prev_y, x, y, c, w=w)
            prev_x, prev_y = x, y

    def vgrad(self, y0, y1, c0, c1):
        span = max(1, y1 - y0)
        for y in range(max(0, y0), min(self.height, y1 + 1)):
            t = (y - y0) / float(span)
            curr_c = lerp_color(c0, c1, t)
            self.hline(0, self.width - 1, y, curr_c)

    def soft_disc(self, cx, cy, r, c0, c1):
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dy2 = dy * dy
            if dy2 <= r2:
                dx_max = int(math.isqrt(r2 - dy2))
                for x in range(cx - dx_max, cx + dx_max + 1):
                    dx = x - cx
                    dist = math.hypot(dx, dy)
                    t = min(1.0, dist / float(r))
                    # Ease out curve for softness
                    t = t * t * (3.0 - 2.0 * t)
                    c = lerp_color(c0, c1, t)
                    self.set(x, y, c)

def save_png(fb, path):
    width = fb.width
    height = fb.height
    
    # Build raw image data with filter byte 0 per scanline
    raw_data = bytearray()
    row_size = width * 3
    for y in range(height):
        raw_data.append(0) # filter type 0: None
        start = y * row_size
        raw_data.extend(fb.buf[start:start + row_size])
        
    compressed = zlib.compress(bytes(raw_data), level=6)
    
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    
    png = bytearray(b'\x89PNG\r\n\x1a\n')
    png.extend(chunk(b'IHDR', ihdr_data))
    png.extend(chunk(b'IDAT', compressed))
    png.extend(chunk(b'IEND', b''))
    
    with open(path, "wb") as f:
        f.write(png)

def draw_background(fb):
    # Warm cream-to-peach vertical gradient background
    fb.vgrad(0, 1024, (255, 245, 230), (245, 205, 175))
    
    # Soft golden sun glow in the upper right
    fb.soft_disc(820, 200, 320, (255, 240, 200), (245, 205, 175))
    
    # Soft bokeh dots (golden and warm white)
    bokeh_dots = [
        (200, 150, 45, (255, 252, 240)),
        (320, 280, 25, (255, 248, 230)),
        (120, 380, 30, (255, 245, 225)),
        (850, 450, 40, (255, 250, 235)),
        (900, 100, 20, (255, 255, 240)),
        (650, 180, 35, (255, 248, 230))
    ];
    for (bx, by, br, bc) in bokeh_dots:
        fb.soft_disc(bx, by, br, bc, (245, 205, 175))
        
    # Gentle floor shadow under blanket and cat
    fb.ellipse(512, 850, 400, 90, (225, 180, 150))

def draw_prop(fb):
    # Cream knitted blanket filling the bottom of the frame
    fb.vgrad(600, 1024, (248, 240, 225), (232, 220, 200))
    
    # Blanket texture (cable knit waves and cross-hatch folds)
    for y in range(630, 1024, 45):
        for x in range(0, 1024, 60):
            fb.arc(x + 30, y, 25, 0, math.pi, (220, 205, 185), w=4)
            fb.arc(x, y + 22, 25, math.pi, 2 * math.pi, (238, 225, 205), w=4)

    # Blanket folds and draping contours
    fb.ellipse(300, 750, 220, 80, (230, 215, 195))
    fb.ellipse(720, 780, 250, 90, (230, 215, 195))
    fb.rect(0, 920, 1024, 1024, (215, 200, 180))
    
    # Soft plush trim/edge of the blanket
    for i in range(0, 1024, 20):
        fb.circle(i, 615, 16, (250, 242, 230))

    # Small pink yarn ball at (780, 720)
    fb.soft_disc(780, 720, 50, (255, 150, 175), (210, 90, 120))
    # Yarn ball texture lines
    fb.arc(780, 720, 45, 0, 2 * math.pi, (255, 200, 215), w=3)
    fb.arc(780, 720, 30, 0, math.pi, (190, 70, 100), w=2)
    fb.line(740, 700, 820, 740, (255, 220, 230), w=2)
    fb.line(735, 740, 815, 700, (190, 70, 100), w=2)
    
    # Loose yarn string trailing from the ball onto the blanket
    fb.line(750, 750, 680, 790, (255, 150, 175), w=3)
    fb.line(680, 790, 630, 760, (255, 150, 175), w=3)
    fb.line(630, 760, 580, 810, (255, 150, 175), w=2)

def draw_cat(fb):
    # Cute big black kitten filling the centre
    
    # Body and chest nestled into blanket
    fb.ellipse(512, 700, 210, 170, (25, 25, 25))
    
    # Tiny front paws resting on the blanket
    fb.ellipse(420, 760, 55, 45, (25, 25, 25))
    fb.ellipse(604, 760, 55, 45, (25, 25, 25))
    # Paw toe beans (pink cute pads)
    fb.circle(410, 770, 8, (255, 180, 195))
    fb.circle(425, 775, 6, (255, 180, 195))
    fb.circle(594, 770, 8, (255, 180, 195))
    fb.circle(609, 775, 6, (255, 180, 195))

    # Round head centred around (512, 450) with radius ~185
    fb.circle(512, 450, 185, (25, 25, 25))
    
    # Chubby cheek fluffs
    fb.circle(360, 480, 65, (25, 25, 25))
    fb.circle(664, 480, 65, (25, 25, 25))

    # Left Ear (Upright triangle)
    left_ear_pts = [(330, 360), (430, 240), (470, 380)]
    fb.poly(left_ear_pts, (25, 25, 25))
    left_inner = [(355, 350), (425, 260), (445, 360)]
    fb.poly(left_inner, (255, 180, 195))

    # Right Ear (FLOOPED sideways / folded)
    right_ear_pts = [(690, 360), (620, 220), (550, 340)]
    fb.poly(right_ear_pts, (25, 25, 25))
    # Flopped tip softening down to the right
    fb.ellipse(660, 330, 40, 25, (25, 25, 25))
    right_inner = [(665, 345), (615, 250), (575, 330)]
    fb.poly(right_inner, (255, 180, 195))

    # Huge sparkling green eyes
    # Left Eye
    fb.ellipse(420, 440, 52, 60, (15, 15, 15))
    fb.ellipse(420, 440, 46, 54, (40, 200, 120))
    # Pupil (vertical slit)
    fb.ellipse(420, 440, 14, 38, (10, 10, 10))
    # Eye highlights (sparkles)
    fb.circle(405, 415, 12, (255, 255, 255))
    fb.circle(435, 460, 6, (255, 255, 255))

    # Right Eye
    fb.ellipse(604, 440, 52, 60, (15, 15, 15))
    fb.ellipse(604, 440, 46, 54, (40, 200, 120))
    # Pupil (vertical slit)
    fb.ellipse(604, 440, 14, 38, (10, 10, 10))
    # Eye highlights (sparkles)
    fb.circle(589, 415, 12, (255, 255, 255))
    fb.circle(619, 460, 6, (255, 255, 255))

    # Pink blush cheeks under eyes
    fb.soft_disc(375, 490, 30, (255, 160, 180), (25, 25, 25))
    fb.soft_disc(649, 490, 30, (255, 160, 180), (25, 25, 25))

    # Tiny pink triangle nose
    nose_pts = [(512, 490), (497, 475), (527, 475)]
    fb.poly(nose_pts, (255, 150, 175))

    # Small smiling mouth (ω shape)
    fb.arc(492, 500, 20, 0, math.pi * 0.7, (60, 40, 40), w=3)
    fb.arc(532, 500, 20, math.pi * 0.3, math.pi, (60, 40, 40), w=3)

    # Thin delicate whiskers
    # Left whiskers
    fb.line(340, 495, 450, 505, (230, 230, 230), w=2)
    fb.line(330, 515, 445, 515, (230, 230, 230), w=2)
    fb.line(340, 535, 450, 525, (230, 230, 230), w=2)
    # Right whiskers
    fb.line(684, 495, 574, 505, (230, 230, 230), w=2)
    fb.line(694, 515, 579, 515, (230, 230, 230), w=2)
    fb.line(684, 535, 574, 525, (230, 230, 230), w=2)

    # Tiny cute head highlight for glossy fur sheen under warm light
    fb.ellipse(512, 280, 70, 25, (50, 50, 50))

def draw_scene(fb):
    draw_background(fb)
    draw_prop(fb)
    draw_cat(fb)

import os

def main():
    fb = FB(1024, 1024)
    draw_scene(fb)
    output_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, 'entry.png')
    save_png(fb, path)

if __name__ == '__main__':
    main()