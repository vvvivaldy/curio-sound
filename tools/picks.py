"""Small task-oriented index that fits into text-only tools."""
from pathlib import Path
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import library as lib

GROUPS = {
    "Apps and interfaces": "kit-click-button-soft kit-click-mouse-soft kit-click-toggle-on-soft kit-click-toggle-off-soft kit-notification-success-soft kit-notification-error-soft kit-notification-message-in-soft kit-keyboard-typing-steady-medium sfx-832c83c11f4584 sfx-424f5a9b2dff04",
    "Editing and titles": "kit-whoosh-fast-soft kit-swipe-fast-soft kit-pop-small-in kit-appear-flip-quick kit-impact-medium-soft kit-impact-deep-firm kit-riser-1s-soft kit-reverse-whoosh-short-soft kit-sting-warm-short kit-shimmer-short-soft kit-data-countup-short kit-data-number-land kit-digital-glitch-subtle kit-move-zoom-in",
    "Foley and movement": "kit-writing-pen-write kit-props-page-turn kit-mechanical-shutter-light kit-money-coin-drop ear-design-door-knock ear-design-step-gravel ear-design-train-pass ear-design-applause-audience",
    "Ambience and nature": "ear-design-room-tone-quiet ear-design-city-street ear-design-cafe-busy ear-design-forest-morning ear-design-rain-leaves ear-design-wind-trees ear-design-waves-rocks ear-design-fire-camp ear-design-dog-bark esc-1-17367-a-10",
    "Games": "sfx-b95da856af5143 ear-design-coin-chip ear-design-jump-chip ear-design-one-up-chip ear-design-drone-dark sfx-72a2271c9d6f14",
    "Music": "saf-9173c0a8db750bfd fma-065651 saf-45db45664399689d fma-088931 saf-e9b3c1b60440fcc9 saf-3d732096935726af saf-ccd33792a1fec3ea saf-c933d85c18aa30dc fma-140389 fma-134445"
}

if __name__=="__main__":
    db=lib.read()
    out={name:[dict(id=k,title=db[k]["title"],duration_ms=db[k]["duration_ms"],sync_ms=db[k]["sync_ms"],
                    policy=db[k]["policy"],path=db[k]["path"]) for k in keys.split()] for name,keys in GROUPS.items()}
    (lib.CAT/"picks.json").write_text(json.dumps(out,ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
