"""Make sample thumbnails with real AI pictures into previews/ (to judge the style)."""
import sys

import thumb_v2
from config import ROOT
from image_provider import get_provider
from thumbnail import THUMB_STYLE

OUT = ROOT / "previews"
SAMPLES = [
    ("family serial", "2", "Split composition: LEFT half: an elderly Tamil mother in a simple cotton saree sitting alone and crying on her suitcase inside a big airport; RIGHT half: the same mother now smiling proudly in a rich silk saree with gold jewellery beside a black luxury car, her shocked son in the background",
     {"line1": "அம்மாவை தனியாக ஏர்போர்ட்டில் விட்ட மகன்…", "line2": "கடைசியில் நடந்தது என்ன?", "ribbon": "கோடீஸ்வரியாக திரும்பி வந்த அம்மா!"}),
    ("horror", "1", "Night, misty Tamil Nadu ghat road: close-up of a terrified bus conductor in khaki uniform holding a ticket machine in the foreground, behind him an old government town bus with dim lights, a pale woman in a white saree sitting alone at the last window seat, eerie blue and red lighting",
     {"title": "கடைசி பேருந்து", "tagline": "14 பயணிகள்… 15 டிக்கெட் யாருக்கு?"}),
    ("family serial", "", "Split composition: LEFT half: a young Tamil woman in a simple churidar laughing with a car driver in uniform beside a taxi; RIGHT half: the same man in an expensive suit stepping out of a mansion with bodyguards, the woman staring at him in shock",
     {"line1": "டிரைவர் என்று காதலித்தாள்…", "line2": "அவன் யார் என்று தெரிந்ததும்..!"}),
    ("adventure", "3", "A young Tamil man and a girl with a torch standing small at the entrance of a gigantic ancient temple cave, huge stone statue eyes glowing gold in the darkness above them, dramatic light rays, sense of discovery and danger",
     {"line1": "மலைக்கோயிலுக்குள் ஒளிந்திருந்த ரகசியம்…", "line2": "உள்ளே என்ன இருந்தது?"}),
]


DOOMSDAY = [
    ("horror", "1", "Chennai Marina beach at night, the whole sky blood red and violet with a gigantic glowing solar storm swirling above the sea, city buildings going dark one by one, close-up in the foreground of a terrified young Tamil woman scientist with glasses holding a tablet and her scared little brother clutching her arm, epic disaster movie scale",
     {"title": "டூம்ஸ்டே", "tagline": "சென்னைக்கு இன்னும் 7 நாள் தான்!"}),
    ("family serial", "", "Split composition: LEFT half: a normal busy Chennai street in bright daylight with buses and people; RIGHT half: the same street at night completely dark and empty, a red sky, one Tamil family with torches standing together in fear",
     {"line1": "உலகம் இருட்டாக 7 நாள்…", "line2": "யாருக்கும் தெரியாத ரகசியம்!", "ribbon": "டூம்ஸ்டே தொடர் ஆரம்பம்!"}),
]


DECENT_SAMPLES = [   # 9 Dec 2026: the real family face-thumbnail prompt + story scenes with a man and a woman
    ("family emotional", "", "FACE:A father who avoids looking at his daughter after she gets a medical college seat; daughter Nandhini, 19, holding her admission letter",
     {"line1": "அப்பா ஏன் இப்படி பண்றாரு…", "line2": "என் வெற்றியை வெறுக்கிறாரா?"}),
    ("family emotional", "", "FACE:A son who sold his mother's house; mother Revathi, 62, standing outside with a bag",
     {"line1": "62 வயசுல நடுத்தெருவில் அம்மா…", "line2": "மகன் செய்த துரோகம்!"}),
    ("family emotional", "", "SCENE:Medium shot from the waist up, Nandhini, 19, surprised with mouth open, showing a letter to her father Selvam, 50, who looks away worried, in their small home in the morning",
     {"line1": "அப்பாவின் ரகசியம்…", "line2": "கடைசியில் என்ன?"}),
    ("family emotional", "", "SCENE:Medium shot, Vetri, 28, raising his hand to stop Iniya, 26, who turns back in shock, on a village street in the afternoon",
     {"line1": "யார் அந்த ஆள்…", "line2": "இனியா கண்டுபிடித்த உண்மை!"}),
]


def main():
    OUT.mkdir(exist_ok=True)
    prov = get_provider()
    import os
    samples = {"doomsday": DOOMSDAY, "decent": DECENT_SAMPLES}.get(os.environ.get("SAMPLE"), SAMPLES)
    for i, (genre, part, scene, texts) in enumerate(samples):
        bg = OUT / f"bg_{i}.png"
        if scene.startswith(("FACE:", "SCENE:")):
            from characters import DECENT
            from config import IMAGE_STYLE
            kind, body = scene.split(":", 1)
            if kind == "FACE":
                body = ("Two people standing apart with a clear gap between them, side by side facing the camera, "
                        "chest-up: on the left the wronged person, surprised and sad, eyes wide open, mouth slightly "
                        "open; on the right the other person, worried or arguing with a raised hand; natural homely "
                        "faces, no make-up, bright daylight, light clean background, cheerful colours, decent family "
                        "TV-serial look, modest traditional clothes; " + body + ". " + THUMB_STYLE)
            else:
                body = f"{body}. Rules: {DECENT}. {IMAGE_STYLE}"
            from image_provider import house_style
            bg.write_bytes(prov.generate(house_style(body), seed=4242 + i))
        else:
            bg.write_bytes(prov.generate(f"{scene}. South Indian setting. {THUMB_STYLE}", seed=4242 + i))
        prefix = "doomsday" if samples is DOOMSDAY else ("decent" if samples is DECENT_SAMPLES else "thumb")
        path, layout = thumb_v2.make(bg, texts, OUT / f"{prefix}_{i}.jpg", genre, i, part)
        bg.unlink()
        print("made", path, layout)
    return 0


def layout_name(genre, i):
    c = thumb_v2.GENRE_LAYOUTS.get(genre, list(thumb_v2.LAYOUTS))
    return c[i % len(c)]


if __name__ == "__main__":
    sys.exit(main())
