/**
 * The mouth from the side, the lips on the left.
 *
 * After "Voiceless alveolo-palatal fricative articulation" by Tavin and Nardog, Wikimedia Commons,
 * and their drawings for [s] and [x], CC BY-SA 4.0, and under the same licence. Cut to the mouth, with
 * labels. The tongue for zh, ch, sh and r is drawn anew: the one of that series is curled back, which
 * Mandarin does not do.
 */

import type { Tongue } from "./content";

const THROAT = "M256 488L281 488C279 479 274 463 279 455C285 451 294 437 279 431C272 420 285 414 286 408C289 399 284 394 281 388C279 368 282 346 296 322C328 277 322 274 313 283C306 290 300 303 295 309C288 313 285 306 291 302";
const JAW = "C71 187 56 207 67 224C80 242 79 240 77 252C74 268 46 300 86 327C151 336 265 293 265 353C266 371 250 392 249 407C248 438 260 460 256 488Z";
const TEETH = "L105 224C101 218 95 204 90 201";
const TONGUES = {
  down: "C297 298 310 253 301 231C261 138 211 123 180 124C139 124 89 182 132 192C142 198 126 225 108 191",
  up: "C297 298 306 258 300 232C288 184 256 162 228 157C204 154 187 162 172 156C162 151 158 138 149 136C137 134 131 147 136 161C142 177 149 186 140 198C130 209 114 205 108 191",
  teeth: "C297 290 295 289 295 264C293 189 246 128 183 141C170 143 156 151 144 152C112 154 99 163 123 181C128 197 126 216 108 191",
  back: "C297 298 299 255 301 231C299 191 293 119 246 115C195 112 153 157 159 182C165 219 126 231 108 191",
};
const PALATE = "M262 112C270 113 279 114 288 117C296 119 301 130 305 137C322 180 334 151 326 131C322 118 320 105 312 94C306 90 296 94 289 93C284 93 279 93 274 93C251 93 226 96 206 96C197 96 188 96 178 96C153 97 128 98 103 96C89 96 75 95 61 97C55 98 49 101 48 107C47 112 51 115 55 117C63 124 67 136 65 147C64 154 61 160 58 167C56 171 57 177 62 180C69 184 79 182 83 175C87 167 85 159 90 152C91 150 93 150 94 151C96 152 96 155 96 157C96 163 96 169 97 175C103 172 106 164 107 158C127 149 134 137 141 126C147 120 154 115 162 113C171 112 179 110 188 109C205 107 223 108 241 110Z";

/** The part of the tongue that the text speaks of. */
const POINT = { down: [123, 180], up: [146, 145], teeth: [115, 164], back: [246, 122] } as const;
const SAYS = {
  down: "The tip of the tongue rests behind the lower teeth. The front of the tongue is raised.",
  up: "The tip of the tongue points up, to just behind the gum ridge. It is not curled over.",
  teeth: "The tip of the tongue is close behind the upper front teeth.",
  back: "The back of the tongue is raised towards the soft palate. The tip does nothing.",
};

export function Mouth({ tongue, closes }: { tongue: Tongue; closes?: boolean }) {
  const [x, y] = POINT[tongue];
  return (
    <figure className="mouth">
      <svg viewBox="0 84 330 226" role="img" aria-label={SAYS[tongue]}>
        <path d={PALATE} />
        <path d={THROAT + TONGUES[tongue] + TEETH + JAW} />
        <circle cx={x} cy={y} r="5" />
        <path className="pointer" d={`M${x} ${y}L176 226M107 208L176 262M124 148L30 132`} />
        <text x="180" y="236">{tongue === "back" ? "back" : "tip"} of the tongue</text>
        <text x="180" y="272">lower teeth</text>
        <text x="0" y="120">gum</text>
        <text x="0" y="136">ridge</text>
        <text x="8" y="216">lips</text>
      </svg>
      <figcaption>
        {SAYS[tongue]}
        {closes && " This is the moment of the hiss. Just before it, the tongue touches and stops the air."}
      </figcaption>
    </figure>
  );
}
