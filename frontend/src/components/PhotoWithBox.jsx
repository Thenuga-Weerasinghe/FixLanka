import { media } from "../api.js";

// Shows a photo with the AI's outline drawn on it. box = [ymin, xmin, ymax, xmax] on a 0-1000 scale.
export default function PhotoWithBox({ src, box, label, caption }) {
  if (!src) return null;
  const ok = Array.isArray(box) && box.length === 4 && box[2] > box[0] && box[3] > box[1];
  return (
    <figure className="photo">
      <div className="photo-frame">
        <img src={media(src)} alt={caption || "photo"} loading="lazy" />
        {ok && (
          <div className="ai-box" style={{
            top: `${box[0] / 10}%`, left: `${box[1] / 10}%`,
            height: `${(box[2] - box[0]) / 10}%`, width: `${(box[3] - box[1]) / 10}%`,
          }}>{label && <span>{label}</span>}</div>
        )}
      </div>
      {caption && <figcaption>{caption}</figcaption>}
    </figure>
  );
}
