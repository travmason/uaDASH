// Codec of LVGL .bin pictures (lv_image_header_t, 12 bytes, little-endian):
//   [0] magic 0x19  [1] colour format  [2..3] flags  [4..5] width  [6..7] height
//   [8..9] stride (bytes per row)  [10..11] reserved
// The dash reads such files with LVGL's own decoder, so PNG/JPG are converted here, in the browser.
//   0x12 RGB565   - opaque, 2 bytes per pixel (backgrounds)
//   0x10 ARGB8888 - with transparency, 4 bytes per pixel in the order B,G,R,A (needles)
const LvBin = (() => {
    const MAGIC = 0x19;
    const CF_ARGB8888 = 0x10, CF_XRGB8888 = 0x11, CF_RGB565 = 0x12;
    const MAX_SIDE = 480;

    function header(cf, w, h, stride) {
        const hd = new Uint8Array(12);
        const dv = new DataView(hd.buffer);
        hd[0] = MAGIC;
        hd[1] = cf;
        dv.setUint16(4, w, true);
        dv.setUint16(6, h, true);
        dv.setUint16(8, stride, true);
        return hd;
    }

    // ImageData -> .bin (ArrayBuffer): ARGB8888 if any pixel is transparent, else RGB565.
    function encode(img) {
        const { width: w, height: h, data } = img;
        let alpha = false;
        for (let i = 3; i < data.length; i += 4) {
            if (data[i] < 255) { alpha = true; break; }
        }
        const bpp = alpha ? 4 : 2;
        const out = new Uint8Array(12 + w * h * bpp);
        out.set(header(alpha ? CF_ARGB8888 : CF_RGB565, w, h, w * bpp), 0);
        let o = 12;
        for (let i = 0; i < data.length; i += 4) {
            const r = data[i], g = data[i + 1], b = data[i + 2], a = data[i + 3];
            if (alpha) {
                out[o++] = b; out[o++] = g; out[o++] = r; out[o++] = a;
            } else {
                const v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3);
                out[o++] = v & 0xFF; out[o++] = v >> 8;
            }
        }
        return { buf: out.buffer, w, h, alpha };
    }

    // .bin -> canvas (for the preview). null - unsupported format.
    function decode(buf) {
        if (buf.byteLength < 12) return null;
        const u8 = new Uint8Array(buf);
        const dv = new DataView(buf);
        if (u8[0] !== MAGIC) return null;
        const cf = u8[1], w = dv.getUint16(4, true), h = dv.getUint16(6, true), stride = dv.getUint16(8, true);
        if (!w || !h || ![CF_ARGB8888, CF_XRGB8888, CF_RGB565].includes(cf)) return null;
        const bpp = cf === CF_RGB565 ? 2 : 4;
        if (stride < w * bpp || buf.byteLength < 12 + stride * h) return null;
        const canvas = document.createElement('canvas');
        canvas.width = w; canvas.height = h;
        const ctx = canvas.getContext('2d');
        const id = ctx.createImageData(w, h);
        for (let y = 0; y < h; y++) {
            let p = 12 + y * stride;
            for (let x = 0; x < w; x++) {
                const o = (y * w + x) * 4;
                if (cf === CF_RGB565) {
                    const v = u8[p] | (u8[p + 1] << 8);
                    id.data[o] = ((v >> 11) & 31) * 255 / 31;
                    id.data[o + 1] = ((v >> 5) & 63) * 255 / 63;
                    id.data[o + 2] = (v & 31) * 255 / 31;
                    id.data[o + 3] = 255;
                } else {
                    id.data[o] = u8[p + 2]; id.data[o + 1] = u8[p + 1]; id.data[o + 2] = u8[p];
                    id.data[o + 3] = cf === CF_ARGB8888 ? u8[p + 3] : 255;
                }
                p += bpp;
            }
        }
        ctx.putImageData(id, 0, 0);
        return canvas;
    }

    // An image file (PNG/JPG/WebP...) -> .bin; bigger ones are scaled down to 480 px.
    // screen = {w, h}: a screen background instead - scaled to fill exactly w x h (centred, the overflow cut
    // off) and made opaque (RGB565), since the dash draws it as it is under everything.
    async function fromImageFile(file, screen) {
        const bmp = await createImageBitmap(file);
        let w, h, dx = 0, dy = 0, dw, dh;
        if (screen) {
            w = screen.w; h = screen.h;
            const k = Math.max(w / bmp.width, h / bmp.height);
            dw = bmp.width * k; dh = bmp.height * k; dx = (w - dw) / 2; dy = (h - dh) / 2;
        } else {
            const k = Math.min(1, MAX_SIDE / Math.max(bmp.width, bmp.height));
            w = dw = Math.max(1, Math.round(bmp.width * k)); h = dh = Math.max(1, Math.round(bmp.height * k));
        }
        const canvas = document.createElement('canvas');
        canvas.width = w; canvas.height = h;
        const ctx = canvas.getContext('2d');
        if (screen) { ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h); }
        ctx.drawImage(bmp, dx, dy, dw, dh);
        bmp.close();
        return encode(ctx.getImageData(0, 0, w, h));
    }

    return { encode, decode, fromImageFile };
})();
