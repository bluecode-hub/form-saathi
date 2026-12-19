"""Which state a PIN code is in, from its first digits. Where a postal area crosses
a state border, both states are given, so nobody is ruled out by mistake."""

JK, HP, UK, UP = "Jammu and Kashmir", "Himachal Pradesh", "Uttarakhand", "Uttar Pradesh"
PY, TN, MH, AP, TS = "Puducherry", "Tamil Nadu", "Maharashtra", "Andhra Pradesh", "Telangana"
DNH = "Dadra & Nagar Haveli and Daman & Diu"

_TWO = {
    "11": "Delhi", **dict.fromkeys(("12", "13"), "Haryana"), **dict.fromkeys(("14", "15", "16"), "Punjab"),
    "17": HP, "18": JK, "19": JK, **{str(n): UP for n in range(20, 29)}, **{str(n): "Rajasthan" for n in range(30, 35)},
    **{str(n): "Gujarat" for n in range(36, 40)}, **{str(n): MH for n in range(40, 45)},
    **{str(n): "Madhya Pradesh" for n in range(45, 49)}, "49": "Chhattisgarh", "50": TS,
    **{str(n): AP for n in (51, 52, 53)}, **{str(n): "Karnataka" for n in range(56, 60)},
    **{str(n): TN for n in range(60, 65)}, **{str(n): "Kerala" for n in (67, 68, 69)},
    **{str(n): "West Bengal" for n in range(70, 75)}, **{str(n): "Odisha" for n in (75, 76, 77)}, "78": "Assam",
    **{str(n): "Bihar" for n in (80, 81, 82, 84, 85)}, "83": "Jharkhand",
}
_THREE = {
    "160": ("Chandigarh", "Punjab"), "140": ("Chandigarh", "Punjab"), "194": ("Ladakh",),
    "244": (UP, UK), "246": (UP, UK), "247": (UP, UK), "262": (UP, UK), "248": (UK,), "249": (UK,), "263": (UK,),
    "362": ("Gujarat", DNH), "396": ("Gujarat", DNH), "403": ("Goa",), "507": (TS, AP), "533": (AP, PY),
    "605": (TN, PY), "607": (TN, PY), "609": (TN, PY), "673": ("Kerala", PY), "682": ("Kerala", "Lakshadweep"),
    "737": ("Sikkim",), "744": ("Andaman and Nicobar Islands",),
    **{str(n): ("Arunachal Pradesh",) for n in (790, 791, 792)}, "793": ("Meghalaya",), "794": ("Meghalaya",),
    "795": ("Manipur",), "796": ("Mizoram",), "797": ("Nagaland",), "798": ("Nagaland",), "799": ("Tripura",),
    "813": ("Bihar", "Jharkhand"), "814": ("Bihar", "Jharkhand"), "815": ("Jharkhand",), "816": ("Jharkhand",),
    "822": ("Jharkhand",), **{str(n): ("Jharkhand",) for n in range(825, 830)},
}


def states_of(pin: str | None) -> tuple[str, ...]:
    """The possible states. Empty if the PIN code is missing or not known."""
    if not pin or len(pin) != 6 or not pin.isdigit():
        return ()
    if pin[:3] in _THREE:
        return _THREE[pin[:3]]
    return (_TWO[pin[:2]],) if pin[:2] in _TWO else ()
