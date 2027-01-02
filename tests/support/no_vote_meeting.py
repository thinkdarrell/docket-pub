"""One small made-up council meeting whose items stand for every rule that gives a no-vote reason, and for every way
an item has none (plan `birmingham-vote-rematch`, M6). The minutes and the agenda are in the clerk's forms, as
`read_passages` and `item_sections` read them; no street, company or person in them is a real one.

`ROWS` are the meeting's rows of `agenda_items` in the order the city's list stores them: `(key, title, description,
number, is_consent)`. A heading row has no number. `EXPECTED` says what the documents say of each item:
`(reason, source, basis, withheld)`.
"""

from __future__ import annotations

CLIP = "9501"

AYES = ("and upon the roll being called the vote was as follows:\n"
        "Ayes: Abbott, Hoyt, Parker, Scales, Austin\n"
        "Nays: None\n"
        "The vote was then announced by the City Clerk, whereupon the Presiding Officer declared\n")
MOVED = ("The resolution was read by the City Clerk, whereupon Councilmember Hoyt moved its\n"
         "adoption which motion was seconded by Councilmember Abbott, " + AYES)

PAVING = "A Resolution approving payment to Quillfeather Paving Company for resurfacing Cedarbrook Terrace"
MOWING = "A Resolution approving payment to Brackenridge Mowing Cooperative for trimming Juniper Hollow medians"
CONSENT = "A Resolution determining that the dilapidated structure located at 4417 Marigold Crescent be demolished"
JOINED = "A Resolution awarding the towing bid of Hollowell Wrecker Service for abandoned motorcycles"
# Most of its words stand in the roll call on the paving payment beside it, which is another item's.
WITHDRAWN_BY_AGENDA = "A Resolution approving payment to Quillfeather Paving Company for resurfacing Larkspur Court"
WITHDRAWN_BY_MINUTES = "A Resolution accepting a fountain donated by the Evergreen Horticultural Fellowship"
DEFERRED = "An Ordinance vacating the alley behind Larkspur Junction at the petition of Dunmore Foundry"
REFERRED = "An Ordinance regulating sidewalk vending carts near Magnolia Stadium turnstiles"
HELD_OVER = "An Ordinance renaming Thistledown Boulevard for violinist Cordelia Ashworth"
TABLED = "A Resolution endorsing the statewide kayaking festival proposed by Riverbend Outfitters"
PICKED_UP = "A Resolution purchasing helmets from Ironwood Safety Emporium for the bicycle patrol"
REFERRED_AND_ADOPTED = "A Resolution licensing a dance hall at Velvet Parrot Lounge upon Tamarind Plaza"
PUMP = "Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the sump pump at Firehouse Nineteen"
HYDRANT = "Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the hydrant on Foxglove Parkway"
BOILER = "Receiving the Emergency Repair Notice from the Purchasing Agent relative to the boiler at Gaslight Auditorium"
HEARING = "A public show cause hearing to consider revoking the business license issued to Midnight Otter Billiards"
HEARING_DEFERRED = "A public hearing to consider the appeal of Winifred Oglethorpe from the gable height ruling"
SETTING_A_HEARING = "A Resolution setting a public hearing on Thursday, May 9, 2019 to consider annexing Saffron Meadow"
BUDGET = "An Ordinance TO ADOPT THE TREE CANOPY FUND BUDGET for the fiscal year ending June 30, 2020"
DEBATERS = "Recognition of the Silverleaf Academy debating society for its regional championship"
BOARD = "Two seats upon the Botanical Conservatory Commission expiring in September"
CONDUCT = "Reading of the chamber's courtesy guidelines before the gallery speaks"
CARNIVAL = "An Ordinance amending carnival permit fees for the Halcyon Fairgrounds promenade"
NO_ACTION = "A Resolution petitioning the legislature upon ferry subsidies for Pelican Landing"
# Two matters the consent vote holds most of the words of, and the minutes list whole among those deferred.
ORCHESTRA = "A Resolution granting Tumbleweed Youth Orchestra rehearsal hours at Wisteria Chapel"
TELESCOPE = "A Resolution loaning the Ptolemy Telescope to Basswood Planetarium until October"
CARRIED_OVER = "A Resolution commissioning a mural by sculptor Octavian Reyes beneath the viaduct"

INTRODUCED = "The following resolution was introduced by Councilmember Hoyt:\n"

MINUTES = (
    "REGULAR MEETING OF THE COUNCIL\nOF THE CITY OF BIRMINGHAM\nAPRIL 16, 2019 at 9:30 A.M.\n"
    "The meeting was opened with prayer.\n"
    "The following resolutions and ordinances designated as Consent Agenda items were\n"
    "introduced by the Presiding Officer:\n"
    "RESOLUTION NO. 801-19\n" + CONSENT + ".\n"
    "RESOLUTION NO. 802-19\n" + JOINED + ".\n" + HYDRANT + ".\n"
    "A Resolution granting Tumbleweed Youth Orchestra rehearsal hours.\n"
    "A Resolution loaning the Ptolemy Telescope to Basswood.\n"
    "The resolutions and ordinances introduced as consent agenda matters were read by\n"
    "the City Clerk, all public hearings having been announced, and unanimous consent having\n"
    "been previously granted, Councilmember Abbott moved their adoption which motion was\n"
    "seconded by Councilmember Parker, " + AYES + "said resolutions and ordinances adopted.\n"
    + INTRODUCED + "RESOLUTION NO. 803-19\n" + PAVING + ".\n" + MOVED + "the resolution adopted.\n"
    + INTRODUCED + "RESOLUTION NO. 804-19\n" + MOWING + ".\n" + MOVED + "the resolution adopted.\n"
    "Councilmember Hoyt made a motion which was seconded by Councilmember Scales and adopted,\n"
    "that “" + TABLED + "” be laid on the table.\n"
    "The Clerk read a letter about carnival permit fees. " + CARNIVAL + " was discussed.\n"
    "The following resolution was picked up from the table:\n"
    "RESOLUTION NO. 805-19\n" + PICKED_UP + ".\n" + MOVED + "the resolution adopted.\n"
    + INTRODUCED + "RESOLUTION NO. 806-19\n" + REFERRED_AND_ADOPTED + ".\n" + MOVED + "the resolution adopted.\n"
    "THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE:\n"
    "Councilmember Scales made a motion which was seconded and adopted, that\n" + REFERRED + "\nbe referred.\n"
    + REFERRED_AND_ADOPTED + "\nbe referred.\n"
    "THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED:\n"
    + DEFERRED + "\nbe deferred to April 23, 2019.\n" + HEARING_DEFERRED + "\nbe deferred to April 23, 2019.\n"
    + ORCHESTRA + "\nbe deferred to April 23, 2019.\n" + TELESCOPE + "\nbe deferred to April 23, 2019.\n"
    "THE FOLLOWING MATTER(S) WERE HELD OVER:\n" + HELD_OVER + ".\n"
    "ALL OTHER MATTERS WENT OVER\n"
    "Upon motion by the Presiding Officer, the Council adjourned at 10:51 o'clock a.m.\n"
    "NOTE: The following matters were withdrawn:\n" + WITHDRAWN_BY_MINUTES + ".\n"
)

# The agenda's order of business, for the items the clerk printed; the rest stand only in the city's stored list.
AGENDA = (
    "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE\n"
    "(ph) ITEM 1.\n" + HEARING + "\n(ph) ITEM 2.\n" + HEARING_DEFERRED + "\n"
    "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS\n"
    "ITEM 3.\n" + PAVING + "\nITEM 4.\n" + BOILER + "\n"
    "COMMUNICATIONS FROM THE CITY CLERK\n"
    "ITEM 40.\n" + PUMP + "\nITEM 41.\n" + HYDRANT + "\n"
)

ROWS = (
    ("roll call", "ROLL CALL", None, None, False),
    ("conduct", "ITEM 50.", CONDUCT, "50", False),
    ("presentations", "PRESENTATIONS", None, None, False),
    ("debaters", "ITEM 51.", DEBATERS, "51", False),
    ("budget", "ADDENDUM ITEM 52.", BUDGET, "52", False),
    ("nominations", "NOMINATIONS TO BOARDS AND AGENCIES", None, None, False),
    ("board", "ITEM 53.", BOARD, "53", False),
    ("business", "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE", None, None, False),
    ("hearing", "(ph) ITEM 1.", HEARING, "1", False),
    ("hearing deferred", "(ph) ITEM 2.", HEARING_DEFERRED, "2", False),
    ("paving", "ITEM 3.", PAVING, "3", False),
    ("paving again", "ITEM 3.", "A second row of the paving payment", "3", False),
    ("boiler", "ITEM 4.", BOILER, "4", False),
    ("mowing", "ITEM 5.", MOWING, "5", False),
    ("consent", "CONSENT ITEM 6.", CONSENT, "6", True),
    ("joined", "ITEM 7.", JOINED, "7", False),
    ("withdrawn by agenda", "ITEM 8. WITHDRAWN PER CITY ATTORNEY", WITHDRAWN_BY_AGENDA, "8", False),
    ("withdrawn by minutes", "ITEM 9.", WITHDRAWN_BY_MINUTES, "9", False),
    ("deferred", "P ITEM 10.", DEFERRED, "10", False),
    ("referred", "ITEM 11.", REFERRED, "11", False),
    ("held over", "ITEM 12.", HELD_OVER, "12", False),
    ("tabled", "ITEM 13. TABLED", TABLED, "13", False),
    ("picked up", "TABLED ITEM 14.", PICKED_UP, "14", False),
    ("referred and adopted", "ITEM 15.", REFERRED_AND_ADOPTED, "15", False),
    ("setting a hearing", "ITEM 16.", SETTING_A_HEARING, "16", False),
    ("carnival", "ITEM 17.", CARNIVAL, "17", False),
    ("no action", "ITEM 18. NO ACTION", NO_ACTION, "18", False),
    ("carried over", "ITEM 19. CARRIED OVER", CARRIED_OVER, "19", False),
    ("no text", "ITEM 20.", None, "20", False),
    ("no text withdrawn", "CONSENT ITEM 21. WITHDRAWN", None, "21", True),
    ("orchestra", "CONSENT ITEM 22.", ORCHESTRA, "22", True),
    ("telescope", "ITEM 23.", TELESCOPE, "23", False),
    ("pump", "ITEM 40.", PUMP, "40", False),
    ("hydrant", "ITEM 41.", HYDRANT, "41", False),
)

# What the documents say of each item, were none of them linked: (reason, source, basis, withheld).
EXPECTED = {
    "conduct": ("preliminary", "agenda", "agenda_section", None),
    "debaters": ("presentation", "agenda", "agenda_section", None),
    "budget": (None, None, "nowhere", None),
    "board": ("nomination", "agenda", "agenda_section", None),
    "hearing": ("hearing", "agenda", "agenda_form", None),
    "hearing deferred": ("deferred", "minutes", "minutes_heading", None),
    "paving": (None, None, "roll_call", None),
    "boiler": ("communication", "agenda", "agenda_form", None),
    "mowing": (None, None, "roll_call", None),
    "consent": (None, None, "consent_vote", None),
    "joined": (None, None, "consent_vote", None),
    "withdrawn by agenda": ("withdrawn", "agenda", "agenda_mark", None),
    "withdrawn by minutes": ("withdrawn", "minutes", "minutes_heading", None),
    "deferred": ("deferred", "minutes", "minutes_heading", None),
    "referred": ("referred", "minutes", "minutes_heading", None),
    "held over": ("held_over", "minutes", "minutes_heading", None),
    "tabled": ("tabled", "agenda", "agenda_mark", None),
    "picked up": (None, None, "roll_call", "tabled"),
    "referred and adopted": (None, None, "roll_call", "referred"),
    "setting a hearing": (None, None, "nowhere", None),
    "carnival": (None, None, "elsewhere", None),
    "no action": ("no_action", "agenda", "agenda_mark", None),
    "carried over": ("deferred", "agenda", "agenda_mark", None),
    "no text": (None, None, "no_text", None),
    "no text withdrawn": (None, None, "no_text", None),
    "orchestra": (None, None, "consent_vote", None),
    "telescope": ("deferred", "minutes", "minutes_heading", None),
    "pump": ("communication", "agenda", "agenda_section", None),
    "hydrant": (None, None, "consent_vote", "communication"),
}


def stored_rows() -> list[dict]:
    """The rows as `agenda_items` would give them, ids from 1 in the list's order."""
    return [{"id": place, "key": key, "meeting_id": 1, "title": title, "description": description, "item_number": number,
             "is_consent": consent, "section": None}
            for place, (key, title, description, number, consent) in enumerate(ROWS, start=1)]
