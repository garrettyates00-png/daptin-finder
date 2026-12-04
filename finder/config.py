"""Daptin Finder settings. Edit freely."""

DOG = {
    "name": "Daptin C's",
    "mas_id": "MAS-A-61195",
    "short_id": "61195",
    "sex": "Female",
    "birth_approx": "2026-05-04",   # 6M/14D on 11/18/2026 kennel card
    "weight_lbs": 30,
}

HOME_ZIP = "38133"          # MAS zip; radius searches center here
RADIUS_MILES = 500          # widen if she may have gone on a transport

# Text signals. Strong hits jump straight to a top score.
STRONG_TERMS = ["daptin", "61195", "mas-a-61195", "masa61195", "214976512"]  # 214976512 = her Shelterluv id
COAT_TERMS = ["catahoula", "leopard", "merle", "blue merle", "spotted", "speckled", "dapple"]
FROM_MAS_TERMS = ["memphis animal services", "from mas", "pulled from mas", "mas pull", "memphis shelter"]

# Scores (0-100)
SHOW_THRESHOLD = 10         # saved to the site (45+ = strong, 10-44 = loose look-alike)
ALERT_THRESHOLD = 70        # push notification

# Adopt-a-Pet returns empty pages to automated requests (checked 2026-11-29), so it's off.
# The site links to Adopt-a-Pet for manual checks. Flip to True only if they offer access.
ADOPTAPET_ENABLED = False

# Adopt-a-Pet shelter ids near Memphis (from adoptapet.com/dog-shelters/tennessee/memphis)
ADOPTAPET_SHELTERS = {
    66282: "Memphis Animal Services",
    199214: "RescueVet Inc",
    156707: "City of Bartlett Animal Shelter",
    184318: "Team Memphis Rescue & Support",
    213945: "Mutt Menagerie",
    89274: "ALIVE Rescue Memphis",
    87087: "Happy Dog Rescue TN",
    88326: "Germantown Animal Shelter",
    243847: "The Rescued Pack",
    83277: "Cyan's Private Garden Rescue",
    220020: "Happy Tails Canine Rescue",
    82425: "Real Good Dog Rescue",
    91450: "Woof River Animal Rescue",
    286809: "Collierville Animal Services",
    19029: "Hearts of Gold Pit Rescue",
    273579: "Friends of the Tipton County Animal Shelter",
    74417: "Dogs 2nd Chance Munford",
    188308: "Fayette County Animal Rescue",
    196736: "Good Samaritans for Animals",
}
ADOPTAPET_MAX_PAGES = 6
ADOPTAPET_MAX_NEW_PETS = 450   # per run, keeps runtime sane

# Rescue websites to scan for photos directly (adoptable dog pages).
# Add more as you learn which rescues MAS sends dogs to.
# The scanner also follows up to 4 "adopt/dogs/available" links from each page.
RESCUE_SITES = [
    {"name": "ALIVE Rescue Memphis", "url": "https://aliverescuememphis.org/"},
    {"name": "Blues City Animal Rescue", "url": "https://bluescityanimalrescue.org/"},
    {"name": "HappiDog Animal Rescue", "url": "https://happidogrescue.com/"},
    {"name": "Streetdog Foundation", "url": "https://www.streetdogfoundation.org/"},
    {"name": "Humane Society of Memphis & Shelby County", "url": "https://www.memphishumane.org/"},
    {"name": "Real Good Dog Rescue", "url": "https://realgooddogrescue.com/"},
    {"name": "Hearts of Gold Pit Rescue", "url": "https://www.heartsofgoldpitrescue.com/"},
    {"name": "Tails of Hope Dog Rescue", "url": "https://tailsofhopedogrescue.com/"},
    {"name": "High Forest Humane Society (GetBuddy)", "url": "https://www.getbuddy.com/rescues-and-shelters/681f08624213a868eb0ab191"},
    {"name": "Rescue Me! Tennessee Catahoulas", "url": "https://catahoula.rescueme.org/tennessee"},
]
SITE_MAX_IMAGES = 60   # per site, so one big site can't starve the rest

HTTP_TIMEOUT = 25
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 DaptinFinder/1.0")
