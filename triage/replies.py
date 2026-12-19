"""Reply templates. Every fact in a reply comes from the ticket export, never from a model."""
from datetime import date

SIGN_OFF = "\n\nRegards,\nKelvin Home Appliances Customer Care"
SIGN_OFF_HI = "\n\nDhanyavaad,\nKelvin Home Appliances Customer Care"


def nice_day(visit: date, today: date) -> str:
    delta = (visit - today).days
    label = visit.strftime("%A, %d %B").replace(" 0", " ")
    if delta == 0:
        return f"today ({label})"
    if delta == 1:
        return f"tomorrow ({label})"
    return label


def nice_slot(slot: str) -> str:
    start, end = slot.split("-")
    fmt = lambda t: f"{int(t[:2]) % 12 or 12}{'' if t[3:] == '00' else ':' + t[3:]} {'AM' if int(t[:2]) < 12 else 'PM'}"
    return f"{fmt(start)} and {fmt(end)}"


def product_name(product: str) -> str:
    """'Split AC' -> 'split AC', 'Refrigerator' -> 'refrigerator' (keeps acronyms)."""
    return " ".join(w if w.isupper() else w.lower() for w in product.split())


def scheduled(tid, product, visit, slot, today, lang, follow_up=False):
    product = product_name(product)
    if lang == "hinglish":
        slot_hi = nice_slot(slot).replace(" and ", " se ")
        return (f"Namaste, aapke {product} ka service request {tid} {nice_day(visit, today)} ke liye booked hai, "
                f"{slot_hi} ke beech." + SIGN_OFF_HI)
    opener = ("Sorry you have had to write to us again." if follow_up else "Thank you for writing in.")
    return (f"Hello,\n\n{opener} Your service request {tid} for your {product} is booked for "
            f"{nice_day(visit, today)}, between {nice_slot(slot)}.\n\n"
            f"If this time no longer works for you, reply to this email and we will reschedule." + SIGN_OFF)


def unassigned(tid, product, lang):
    product = product_name(product)
    if lang == "hinglish":
        return (f"Namaste, aapke {product} ka service request {tid} humein mil gaya hai. Abhi technician assign "
                f"ho raha hai. Visit ka time fix hote hi hum aapko call karke batayenge. Der ke liye maafi." + SIGN_OFF_HI)
    return (f"Hello,\n\nWe have your service request {tid} for your {product}. A technician has not been assigned "
            f"yet. We are arranging one now and will call you with the visit time. Sorry for the wait." + SIGN_OFF)


def awaiting_part(tid, product, lang):
    product = product_name(product)
    return (f"Hello,\n\nYour service request {tid} for your {product} is waiting for a spare part. Once the part "
            f"reaches us, we will call you to fix a visit date. Sorry for the delay." + SIGN_OFF)


def ticket_not_found(tid, lang):
    if lang == "hinglish":
        return (f"Namaste, humein {tid} number ka service request nahi mila. Kripya apna ticket number dobara "
                f"check karke bhejiye (SR- ke baad 5 ankon wala number), ya apna registered mobile number bhejiye." + SIGN_OFF_HI)
    return (f"Hello,\n\nWe could not find a service request numbered {tid}. Could you check the number (it is "
            f"SR- followed by five digits) or reply with the mobile number you booked with? We will then share the visit "
            f"details." + SIGN_OFF)


def cancellation_received(tid):
    return (f"Hello,\n\nWe have received your request to cancel service request {tid}. Our team will cancel it "
            f"and confirm by email shortly." + SIGN_OFF)


def safety_holding():
    return ("Hello,\n\nThank you for telling us. Please keep the appliance unplugged and do not use it until a "
            "technician has checked it. A member of our team will call you today to arrange a visit." + SIGN_OFF)


def new_booking():
    return ("Hello,\n\nWe can help with the installation. Please reply with the brand and model, your address with "
            "PIN code, and a photo of the invoice. Our team will call you to fix a date." + SIGN_OFF)
