import { chromium } from "playwright";
import { readFile, writeFile, mkdir } from "node:fs/promises";

const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await mkdir("public/frames/responsive", { recursive: true });
  const indices = [...Array.from({ length: 60 }, (_, index) => index * 5), 299];
  for (const index of indices) {
    const name = "frame_" + String(index + 1).padStart(4, "0") + ".webp";
    const source = await readFile("public/frames/impossible-archive-4k/" + name);
    const data = await page.evaluate(async (base64) => {
      const image = new Image();
      image.src = "data:image/webp;base64," + base64;
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = 960;
      canvas.height = Math.round(image.height * 960 / image.width);
      canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL("image/webp", 0.9).split(",")[1];
    }, source.toString("base64"));
    await writeFile("public/frames/responsive/" + name, Buffer.from(data, "base64"));
  }
} finally {
  await browser.close();
}
