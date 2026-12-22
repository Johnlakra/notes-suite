/*
Part of a fork of the Notesnook project (https://notesnook.com/)
Copyright (C) 2023 Streetwriters (Private) Limited, and fork contributors.
Licensed under the GNU General Public License v3.0 or later. See LICENSE.
*/
import type { EditorAttachment } from "./types";

const readAsDataURL = (file: File) =>
  new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as string);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });

const measure = (src: string) =>
  new Promise<{ width: number; height: number }>((resolve, reject) => {
    const image = new Image();
    image.onload = () =>
      resolve({ width: image.naturalWidth, height: image.naturalHeight });
    image.onerror = () => reject(new Error("Not a readable image."));
    image.src = src;
  });

/** Turns image files into attachments stored inside the document itself. */
export async function inlineImages(files: File[]): Promise<EditorAttachment[]> {
  const images: EditorAttachment[] = [];
  for (const file of files) {
    if (!file.type.startsWith("image/")) {
      console.warn(`[notes-editor] Ignored ${file.name}: handle onPickAttachment and onPasteFiles to support files.`);
      continue;
    }
    const src = await readAsDataURL(file);
    const { width, height } = await measure(src);
    images.push({
      type: "image",
      src,
      filename: file.name,
      mime: file.type,
      size: file.size,
      width,
      height,
      aspectRatio: height ? width / height : 1
    });
  }
  return images;
}

export function pickImages(camera: boolean): Promise<File[]> {
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.multiple = !camera;
    if (camera) input.setAttribute("capture", "environment");
    input.onchange = () => resolve(Array.from(input.files || []));
    input.oncancel = () => resolve([]);
    input.click();
  });
}
