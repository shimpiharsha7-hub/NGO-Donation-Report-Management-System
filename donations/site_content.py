"""
Text shown on the About and Contact pages.

Edit this file to change the foundation's story, team members, gallery captions or contact
details. No database change is needed: save the file, restart the server (or git push).
"""

FOUNDED_YEAR = 2020

ABOUT = [
    "Helping Hands Foundation is a non-profit organisation based in Pune, Maharashtra. "
    "We support families affected by floods, children who cannot afford school, and people "
    "living on the streets in winter.",
    "Every rupee donated through this website is tracked against the campaign it was given to, "
    "and every donor receives an instant receipt. Our reports are open to our trustees and donors, "
    "so everyone can see where the money goes.",
]

VISION = "A society where no family is left without food, shelter or education because of hardship."

MISSION = [
    "Respond quickly to disasters with food, clean water and safe shelter.",
    "Keep children in school by covering books, uniforms and fees.",
    "Protect homeless people from harsh winters with blankets and warm clothing.",
    "Run every campaign transparently, with tracked donations and public updates.",
]

VALUES = [
    ("&#129309;", "Compassion", "We treat every person we help with dignity and respect."),
    ("&#128269;", "Transparency", "Every donation is recorded, receipted and reported."),
    ("&#9889;", "Action", "We turn donations into help on the ground quickly."),
    ("&#127793;", "Sustainability", "We focus on help that lasts beyond a single day."),
]

# Photos: put your images in static/image/gallery/ with these file names.
# Until a file exists, the page shows a coloured tile with the icon and caption instead.
GALLERY = [
    ("image/gallery/gallery1.jpg", "&#127754;", "Flood relief food distribution"),
    ("image/gallery/gallery2.jpg", "&#128218;", "School kits for children"),
    ("image/gallery/gallery3.jpg", "&#129507;", "Winter blanket drive"),
    ("image/gallery/gallery4.jpg", "&#127973;", "Health check-up camp"),
    ("image/gallery/gallery5.jpg", "&#127793;", "Tree plantation with volunteers"),
    ("image/gallery/gallery6.jpg", "&#129309;", "Our volunteer team"),
]

# Sample team for the demo foundation. Replace with real names and roles.
TEAM = [
    ("Ananya Deshpande", "Founder & Director", "Leads the foundation's strategy and partnerships."),
    ("Rohan Kulkarni", "Head of Operations", "Runs relief drives and on-ground logistics."),
    ("Sneha Patil", "Finance & Accounts", "Manages donations, receipts and audit reports."),
    ("Vikram Joshi", "Programs Coordinator", "Plans the education and winter campaigns."),
    ("Priya Shinde", "Volunteer Manager", "Trains and coordinates our volunteer network."),
]

CONTACT = {
    "address": "Helping Hands Foundation, Shivajinagar, Pune, Maharashtra 411005, India",
    "phone": "+91 98765 43210",
    "email": "contact@helpinghands.org",
    "hours": "Monday to Saturday, 10:00 AM to 6:00 PM",
    "map_query": "Shivajinagar, Pune",
}

# What happens when a campaign reaches its goal (shown on the About page).
COMPLETION_POLICY = [
    "The campaign is marked <strong>Goal reached</strong> and stops accepting new donations.",
    "The money raised is used only for that campaign's stated purpose.",
    "Our team posts an <strong>impact update</strong> on the campaign explaining how the funds were used.",
    "Donors can see the campaign's completed status and update from their donor dashboard.",
    "New donations can go to our other active campaigns or to the General fund, which covers urgent needs.",
]
