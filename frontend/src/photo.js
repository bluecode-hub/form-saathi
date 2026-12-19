// Large phone photos are made smaller before upload: it saves mobile data
// and keeps them under the 4 MB limit. Small JPG, PNG and
// WebP files are sent unchanged. Anything else the phone can open, such as an
// iPhone's HEIC photo, or a camera photo with no type, is turned into a JPG.

const MAX_BYTES = 4 * 1024 * 1024;
const SHRINK_ABOVE = 1.5 * 1024 * 1024;
const MAX_SIDE = 2000;

/** Returns a photo that is small enough to send. Throws an error with .photo = "type" | "large". */
export async function preparePhoto(file) {
  if (file.type && !file.type.startsWith("image/")) throw photoError("type");
  const known = /^image\/(jpeg|png|webp)$/.test(file.type);
  if (known && file.size <= SHRINK_ABOVE) return file;
  const picture = await openPicture(file);
  const scale = Math.min(1, MAX_SIDE / Math.max(picture.width, picture.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(picture.width * scale);
  canvas.height = Math.round(picture.height * scale);
  canvas.getContext("2d").drawImage(picture, 0, 0, canvas.width, canvas.height);
  picture.close?.(); // frees memory: phone photos are big
  const small = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
  if (!small || small.size > MAX_BYTES) throw photoError("large");
  return small;
}

async function openPicture(file) {
  try {
    return await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    // Some phone browsers cannot do the above. An ordinary image often still works.
  }
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    return img;
  } catch {
    throw photoError("type");
  } finally {
    URL.revokeObjectURL(url);
  }
}

function photoError(kind) {
  const err = new Error(kind);
  err.photo = kind;
  return err;
}

/** What to tell the person when a photo could not be read: a key in i18n.js. */
export function photoErrorKey(e) {
  if (e.photo === "type") return "photoWrongType";
  if (e.photo === "large" || e.status === 413) return "photoTooLarge";
  if (e.status === 422 || e.status === 404) return "photoUnreadable";
  if (e.status === 503) return "photoUnavailable";
  return "networkError";
}
