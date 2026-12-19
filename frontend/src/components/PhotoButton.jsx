/**
 * With "camera" it opens the phone's camera straight away. One button for both
 * is not enough: some phones then offer only the gallery. The camera button is
 * hidden on laptops (styles.css), where it would open the same file window.
 */
export default function PhotoButton({ camera = false, many = false, icon, label, busy, onPhoto }) {
  return (
    <label className={`btn btn-wide photo-button ${camera ? "btn-primary photo-camera" : "btn-outline"}${busy ? " is-busy" : ""}`}>
      <span aria-hidden="true">{icon}&nbsp;</span>
      {label}
      <input
        type="file"
        className="sr-only"
        accept="image/*"
        capture={camera ? "environment" : undefined}
        multiple={many && !camera}
        disabled={busy}
        onChange={(e) => {
          const files = [...e.target.files];
          e.target.value = ""; // the same photo can be chosen again
          if (files.length) onPhoto(many ? files : files[0]);
        }}
      />
    </label>
  );
}
