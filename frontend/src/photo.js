// Large phone photos are made smaller before upload: it saves mobile data
// and keeps them under the 4 MB limit. Small files are sent unchanged.

const MAX_BYTES = 4 * 1024 * 1024;
const SHRINK_ABOVE = 1.5 * 1024 * 1024;
const MAX_SIDE = 2000;

/** Returns a photo that is small enough to send. Throws an error with .photo = "type" | "large". */
export async function preparePhoto(file) {
  if (!/^image\/(jpeg|png|webp)$/.test(file.type)) throw photoError("type");
  if (file.size <= SHRINK_ABOVE) return file;
  let bitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw photoError("type");
  }
  const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  const small = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
  if (!small || small.size > MAX_BYTES) throw photoError("large");
  return small;
}

function photoError(kind) {
  const err = new Error(kind);
  err.photo = kind;
  return err;
}
