#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py - Indore PG & Hostel Finder static site generator.

Reads data.csv (10,000 rows) and writes a static site into dist/ :
  dist/index.html                      homepage
  dist/<locality_slug>/index.html      50 locality hubs
  dist/pincode-<pincode>/index.html    25 pincode hubs
  dist/<slug>/index.html               10,000 landing pages
  dist/assets/{style.css,app.js,sponsors.js}
  dist/sitemap-1.xml ... sitemap-N.xml (1,000 URLs each), sitemap.xml, robots.txt

Only standard-library modules are used: csv, os, json, html, datetime, collections, math.

Expected data.csv columns (header names are case-insensitive; alternates in brackets):
  slug, name [title, pg_name, hostel_name], locality [area], locality_slug,
  pincode [pin, pin_code], landmark, price_min [min_price], price_max [max_price],
  service [category, type, service_name], turnaround [response_time]
Missing columns fall back to sensible defaults, so the build never crashes on a thin CSV.

To switch a locality's 200 pages to a paying owner WITHOUT rebuilding, edit dist/assets/sponsors.js:
  window.SPONSORS = {"vijay-nagar": {"name": "Sharma Boys PG", "phone": "919800000000"}};
"""

import csv
import os
import json
import html
import datetime
import collections
import math

# ----------------------------------------------------------------------------
# LOCKED CONSTANTS
# ----------------------------------------------------------------------------
SITE_URL = "https://indore-pgfinder.pages.dev"
SITE_NAME = "Indore PG & Hostel Finder – Verified Hostels, PG & Rooms Index"
CITY_NAME = "Indore"
STATE_NAME = "Madhya Pradesh"
DEFAULT_PHONE = "919827060887"
DISPLAY_PHONE = "+91 9827060887"
VIP_COUPON = "VIP150INDORE"

CSV_FILE = "data.csv"
DIST = "dist"
URLS_PER_SITEMAP = 1000
RENT_RANGE_TEXT = "₹3,500 to ₹22,000 / month"

# Add your sister portals here as (label, url) tuples, e.g.
# ("Bhubaneswar PG Finder", "https://your-bbsr-portal.pages.dev")
SISTER_PORTALS = [
    # ("Bhubaneswar PG Finder", "https://example.pages.dev"),
]

CATEGORIES = ["Boys PG", "Girls Hostel", "Co-Living", "1RK Flat"]

NOW = datetime.date.today()
TODAY_ISO = NOW.isoformat()
TODAY_HUMAN = NOW.strftime("%d %B %Y")


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def esc(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    out = "".join(c if c.isalnum() else " " for c in str(s).lower())
    return "-".join(out.split())


def to_int(v, default):
    digits = "".join(c for c in str(v) if c.isdigit())
    return int(digits) if digits else default


def pick(row, keys, default=""):
    for k in keys:
        v = row.get(k)
        if v is not None and str(v).strip():
            return str(v).strip()
    return default


def write(path, content):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ----------------------------------------------------------------------------
# ASSETS (shared CSS / JS keep every HTML page tiny)
# ----------------------------------------------------------------------------
CSS = r"""
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1c2330;background:#f5f7fb;padding-bottom:72px}
a{color:#0b5fff;text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:900px;margin:0 auto;padding:0 14px}
header.top{background:#0f1b3d;color:#fff;padding:10px 0}
header.top .wrap{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
header.top a{color:#fff;font-weight:700}
.crumbs{font-size:13px;margin:12px 0;color:#5b6577}
h1{font-size:25px;line-height:1.25;margin:8px 0}
h2{font-size:20px;margin:0 0 10px}
.badge{display:inline-block;background:#e6f7ec;color:#0a7a35;border:1px solid #b7e4c7;border-radius:99px;padding:3px 10px;font-size:13px;margin:2px 4px 2px 0}
.card{background:#fff;border:1px solid #e2e7f0;border-radius:12px;padding:16px;margin:14px 0}
.quick{border-left:5px solid #0b5fff;background:#eef4ff}
.btn{display:inline-block;border:0;border-radius:10px;padding:12px 16px;font-weight:700;font-size:15px;cursor:pointer;text-align:center;color:#fff!important}
.btn:hover{text-decoration:none;opacity:.92}
.wa{background:#1fa855}.call{background:#0b5fff}.warn{background:#d9480f}.gray{background:#5b6577}
.opt{background:#fff;color:#1c2330;border:2px solid #cfd7e6;border-radius:10px;padding:9px 12px;margin:3px 4px 3px 0;cursor:pointer;font-size:14px}
.opt.sel{border-color:#1fa855;background:#e6f7ec;font-weight:700}
.calc label{display:block;margin:10px 0 4px;font-weight:600}
.calc input[type=range]{width:100%}.calc select{width:100%;padding:9px;border-radius:8px;border:1px solid #cfd7e6}
.total{font-size:22px;font-weight:800;color:#0a7a35}
.row{display:flex;justify-content:space-between;border-bottom:1px dashed #e2e7f0;padding:5px 0}
.sponsor{background:#fff4e5;border:2px dashed #d9480f}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{border:1px solid #e2e7f0;padding:8px;text-align:left}th{background:#f0f3f9}
ul.chk{padding-left:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px}
.grid a{background:#fff;border:1px solid #e2e7f0;border-radius:8px;padding:9px 11px;display:block;font-size:14px}
.coupon{display:none;background:#fffbe6;border:2px solid #f0b400;border-radius:10px;padding:12px;margin-top:10px;font-weight:700}
#search{width:100%;padding:13px;border-radius:10px;border:2px solid #0b5fff;font-size:16px}
.hero{background:#0f1b3d;color:#fff;padding:20px 0}.hero h1{color:#fff}
.sticky{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px;background:#fff;border-top:1px solid #e2e7f0;z-index:50}
.sticky a{flex:1;padding:13px 8px}
footer{font-size:13px;color:#5b6577;text-align:center;padding:20px 14px}
@media(min-width:760px){.sticky{max-width:520px;left:auto;right:16px;bottom:16px;border:1px solid #e2e7f0;border-radius:14px}}
"""

APP_JS = r"""
(function () {
  var DEFAULT_PHONE = "__PHONE__", COUPON = "__COUPON__";
  var S = window.SPONSORS || {};
  var d = document.body.dataset;
  var sp = S[d.locslug] || null;
  var PHONE = (sp && sp.phone) ? String(sp.phone).replace(/\D/g, "") : DEFAULT_PHONE;
  var unlocked = false;
  var fmt = function (n) { return "\u20B9" + Math.round(n).toLocaleString("en-IN"); };
  var $ = function (id) { return document.getElementById(id); };

  function wa(text) {
    var t = text + (unlocked ? " | Coupon: " + COUPON + " (Zero Brokerage + \u20B9500 First-Month Discount)" : "");
    return "https://wa.me/" + PHONE + "?text=" + encodeURIComponent(t);
  }
  function ctx() {
    return d.name ? ("Hi, I saw " + d.name + " in " + d.loc + " (" + d.pincode + ") on " + location.host + ". ")
                  : ("Hi, I am looking for a PG/Hostel in " + (d.loc || "Indore") + ". ");
  }
  function refreshStatic() {
    var els = document.querySelectorAll("a.wa-link");
    for (var i = 0; i < els.length; i++) els[i].href = wa(ctx() + "Please share available rooms, rent and deposit.");
    var t = document.querySelectorAll("a.tel-link");
    for (var j = 0; j < t.length; j++) t[j].href = "tel:+" + PHONE;
  }

  /* Sponsor override */
  var box = $("sponsor-box");
  if (box && sp && sp.name) {
    box.innerHTML = '<h2>\u2705 Official PG Partner for ' + (d.loc || "") + '</h2><p><b>' +
      String(sp.name).replace(/</g, "&lt;") + '</b> is the verified sponsor for this locality. Direct owner enquiry, zero brokerage.</p>' +
      '<a class="btn wa wa-link" href="#">WhatsApp ' + String(sp.name).replace(/</g, "&lt;") + '</a>';
  } else if ($("claim-btn")) {
    $("claim-btn").href = "https://wa.me/" + DEFAULT_PHONE + "?text=" +
      encodeURIComponent("Namaste! I own a PG/Hostel in " + (d.loc || "Indore") + ". I want the exclusive sponsor spot for all 200 pages.");
  }

  /* Rent & deposit calculator */
  var rent = $("rent");
  if (rent) {
    var MULT = { single: 1.3, double: 1.0, triple: 0.8 }, FOOD = 2500;
    var calc = function () {
      var base = +rent.value, share = $("share").value, food = $("food").checked;
      var r = base * MULT[share], f = food ? FOOD : 0, dep = r;
      $("rent-val").textContent = fmt(base);
      $("c-rent").textContent = fmt(r); $("c-food").textContent = fmt(f);
      $("c-dep").textContent = fmt(dep); $("c-total").textContent = fmt(r + f + dep);
      var msg = ctx() + "Rent quote: " + share + " sharing, base " + fmt(base) + "/month -> rent " + fmt(r) +
        (food ? " + mess " + fmt(f) : " (no mess)") + " + deposit " + fmt(dep) +
        " = first-month move-in " + fmt(r + f + dep) + ". Is this available?";
      $("quote-link").href = wa(msg);
      $("quote-link").setAttribute("data-msg", msg);
    };
    rent.addEventListener("input", calc);
    $("share").addEventListener("change", calc);
    $("food").addEventListener("change", calc);
    calc();
  }

  /* 2-step lead builder */
  var pick = { 1: null, 2: null };
  var opts = document.querySelectorAll(".opt");
  function lead() {
    var l = $("lead-link"); if (!l) return;
    l.href = wa(ctx() + "I need: " + (pick[1] || "PG") + ". Move-in: " + (pick[2] || "Immediate") + ".");
  }
  for (var k = 0; k < opts.length; k++) {
    opts[k].addEventListener("click", function () {
      var step = this.getAttribute("data-step"), sibs = document.querySelectorAll('.opt[data-step="' + step + '"]');
      for (var m = 0; m < sibs.length; m++) sibs[m].classList.remove("sel");
      this.classList.add("sel"); pick[step] = this.getAttribute("data-v"); lead();
    });
  }
  var first = document.querySelectorAll('.opt[data-def="1"]');
  for (var n = 0; n < first.length; n++) pick[first[n].getAttribute("data-step")] = first[n].getAttribute("data-v");

  /* Viral group-share coupon unlock */
  var sb = $("share-btn");
  if (sb) {
    sb.addEventListener("click", function () {
      var text = "Indore PG rate guide: verified PG, hostels & rooms, zero brokerage. " + location.href;
      window.open("https://wa.me/?text=" + encodeURIComponent(text), "_blank");
      sb.textContent = "Unlocking your coupon...";
      setTimeout(function () {
        unlocked = true;
        var cb = $("coupon-box");
        cb.style.display = "block";
        cb.innerHTML = "\uD83C\uDF89 Unlocked: <span style='font-size:20px'>" + COUPON + "</span> \u2013 Zero Brokerage + \u20B9500 First-Month Discount. It is auto-attached to your WhatsApp enquiry.";
        sb.textContent = "Coupon unlocked \u2713";
        refreshStatic(); lead();
        if ($("rent")) $("rent").dispatchEvent(new Event("input"));
      }, 2500);
    });
  }

  /* Homepage live search */
  var q = $("search");
  if (q) {
    q.addEventListener("input", function () {
      var v = q.value.toLowerCase().trim(), items = document.querySelectorAll("[data-q]");
      for (var i = 0; i < items.length; i++)
        items[i].style.display = (!v || items[i].getAttribute("data-q").indexOf(v) > -1) ? "" : "none";
    });
  }

  refreshStatic(); lead();
})();
""".replace("__PHONE__", DEFAULT_PHONE).replace("__COUPON__", VIP_COUPON)

SPONSORS_JS = """/* Area-exclusive sponsor overrides. Edit and re-upload - no rebuild needed.
   Key = locality slug. Example:
   window.SPONSORS = {"vijay-nagar": {"name": "Sharma Boys PG", "phone": "919800000000"}};
*/
window.SPONSORS = {};
"""


# ----------------------------------------------------------------------------
# PAGE BUILDING BLOCKS
# ----------------------------------------------------------------------------
def head(title, desc, canonical, extra_schema=""):
    return (
        "<!DOCTYPE html><html lang=\"en-IN\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>" + esc(title) + "</title>"
        "<meta name=\"description\" content=\"" + esc(desc) + "\">"
        "<link rel=\"canonical\" href=\"" + esc(canonical) + "\" />"
        "<meta name=\"robots\" content=\"index,follow,max-snippet:-1\">"
        "<meta property=\"og:type\" content=\"website\">"
        "<meta property=\"og:site_name\" content=\"" + esc(SITE_NAME) + "\">"
        "<meta property=\"og:title\" content=\"" + esc(title) + "\">"
        "<meta property=\"og:description\" content=\"" + esc(desc) + "\">"
        "<meta property=\"og:url\" content=\"" + esc(canonical) + "\">"
        "<meta property=\"og:locale\" content=\"en_IN\">"
        "<meta name=\"twitter:card\" content=\"summary\">"
        "<meta name=\"geo.region\" content=\"IN-MP\"><meta name=\"geo.placename\" content=\"" + CITY_NAME + "\">"
        "<link rel=\"stylesheet\" href=\"/assets/style.css\">"
        + extra_schema +
        "</head>"
    )


def top_bar():
    return (
        "<header class=\"top\"><div class=\"wrap\"><a href=\"/\">🏠 Indore PG Finder</a>"
        "<a class=\"tel-link\" href=\"tel:+" + DEFAULT_PHONE + "\">📞 " + DISPLAY_PHONE + "</a></div></header>"
    )


def sticky_bar():
    return (
        "<div class=\"sticky\"><a class=\"btn call tel-link\" href=\"tel:+" + DEFAULT_PHONE + "\">📞 Call Now</a>"
        "<a class=\"btn wa wa-link\" href=\"https://wa.me/" + DEFAULT_PHONE + "\">💬 WhatsApp</a></div>"
    )


def footer():
    return (
        "<footer>© " + str(NOW.year) + " " + esc(SITE_NAME) + " · " + CITY_NAME + ", " + STATE_NAME +
        " · " + DISPLAY_PHONE + "<br>Independent listing index. Always verify rooms, mess and agreement before paying.</footer>"
        "<script src=\"/assets/sponsors.js\"></script><script src=\"/assets/app.js\" defer></script></body></html>"
    )


def link_list(rows, limit=None):
    out = []
    for r in (rows if limit is None else rows[:limit]):
        out.append("<a href=\"/" + r["slug"] + "/\">" + esc(r["name"]) + " <small>(" + esc(r["service"]) + ")</small></a>")
    return "<div class=\"grid\">" + "".join(out) + "</div>"


def landing_page(r, same, near):
    slug, name, loc, pin = r["slug"], r["name"], r["locality"], r["pincode"]
    pmin, pmax, service, landmark, turn = r["pmin"], r["pmax"], r["service"], r["landmark"], r["turn"]
    url = SITE_URL + "/" + slug + "/"
    price_range = "₹{:,} to ₹{:,} / month".format(pmin, pmax)
    title = "{} in {}, {} – {} | {}".format(name, loc, CITY_NAME, service, price_range)
    desc = ("{} in {} ({}, {}): {} from {}. Zero brokerage, direct owner, verified. Call {}."
            .format(name, loc, landmark, pin, service, price_range, DISPLAY_PHONE))

    faq = [
        ("What is the rent of {} in {}?".format(service, loc),
         "{} in {}, {} typically costs {} depending on sharing type and food.".format(service, loc, CITY_NAME, price_range)),
        ("Is there any brokerage on {}?".format(name),
         "No. Enquiries are routed directly to the owner with zero brokerage. Call or WhatsApp {}.".format(DISPLAY_PHONE)),
        ("How fast can I get a room visit near {}?".format(landmark),
         "{}. Share your move-in date on WhatsApp {} and we will line up a visit.".format(turn, DISPLAY_PHONE)),
    ]
    schema = (
        "<script type=\"application/ld+json\">" + jsonld({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}) + "</script>"
        "<script type=\"application/ld+json\">" + jsonld({
            "@context": "https://schema.org", "@type": "LocalBusiness",
            "name": name, "url": url, "telephone": "+" + DEFAULT_PHONE,
            "priceRange": "₹{:,}-₹{:,}".format(pmin, pmax),
            "description": desc,
            "address": {"@type": "PostalAddress", "addressLocality": loc, "addressRegion": STATE_NAME,
                        "postalCode": pin, "addressCountry": "IN", "streetAddress": landmark},
            "areaServed": CITY_NAME}) + "</script>"
        "<script type=\"application/ld+json\">" + jsonld({
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": loc, "item": SITE_URL + "/" + r["lslug"] + "/"},
                {"@type": "ListItem", "position": 3, "name": service, "item": url}]}) + "</script>"
    )

    p = [head(title, desc, url, schema)]
    p.append("<body data-name=\"{}\" data-loc=\"{}\" data-locslug=\"{}\" data-pincode=\"{}\" data-min=\"{}\" data-max=\"{}\">"
             .format(esc(name), esc(loc), esc(r["lslug"]), esc(pin), pmin, pmax))
    p.append(top_bar())
    p.append("<main class=\"wrap\">")
    p.append("<nav class=\"crumbs\"><a href=\"/\">Home</a> › <a href=\"/{}/\">{}</a> › <span>{}</span></nav>"
             .format(esc(r["lslug"]), esc(loc), esc(service)))
    p.append("<h1>{} in {}, {} – {}</h1>".format(esc(name), esc(loc), CITY_NAME, esc(service)))
    p.append("<span class=\"badge\">🟢 Updated: {}</span><span class=\"badge\">✔ Verified Listing</span>"
             "<span class=\"badge\">Zero Brokerage</span>".format(TODAY_HUMAN))

    p.append("<section class=\"card quick\"><h2>Quick Answer</h2><p><b>{}</b> in <b>{}</b> (near {}, PIN {}) "
             "costs <b>{}</b>. Typical visit/response time: <b>{}</b>. <b>Zero brokerage</b> – you deal directly with the "
             "owner, no middleman.</p>"
             "<a class=\"btn wa wa-link\" href=\"https://wa.me/{}\">💬 WhatsApp Owner</a> "
             "<a class=\"btn call tel-link\" href=\"tel:+{}\">📞 Call {}</a></section>"
             .format(esc(name), esc(loc), esc(landmark), esc(pin), price_range, esc(turn),
                     DEFAULT_PHONE, DEFAULT_PHONE, DISPLAY_PHONE))

    step = 100
    p.append(
        "<section class=\"card calc\" id=\"calc\"><h2>💰 Live PG Rent &amp; Deposit Calculator</h2>"
        "<label for=\"rent\">Monthly base rent: <b id=\"rent-val\"></b></label>"
        "<input type=\"range\" id=\"rent\" min=\"{mn}\" max=\"{mx}\" step=\"{st}\" value=\"{mid}\">"
        "<label for=\"share\">Sharing type</label><select id=\"share\"><option value=\"single\">Single (private)</option>"
        "<option value=\"double\" selected>Double sharing</option><option value=\"triple\">Triple sharing</option></select>"
        "<label><input type=\"checkbox\" id=\"food\"> Include Food / Mess (+₹2,500)</label>"
        "<div style=\"margin-top:12px\"><div class=\"row\"><span>Monthly rent</span><b id=\"c-rent\"></b></div>"
        "<div class=\"row\"><span>Food / mess</span><b id=\"c-food\"></b></div>"
        "<div class=\"row\"><span>Security deposit (1 month)</span><b id=\"c-dep\"></b></div>"
        "<div class=\"row\"><span>First-month move-in total</span><span class=\"total\" id=\"c-total\"></span></div></div>"
        "<p><a class=\"btn wa\" id=\"quote-link\" href=\"https://wa.me/{ph}\">📲 Send Calculated Rent Quote on WhatsApp</a></p>"
        "<small>Estimate only. Final rent and deposit are confirmed by the owner.</small></section>"
        .format(mn=pmin, mx=pmax, st=step, mid=((pmin + pmax) // 2 // step) * step, ph=DEFAULT_PHONE))

    p.append(
        "<section class=\"card\"><h2>⚡ 2-Step WhatsApp Enquiry</h2><p><b>Step 1:</b> What do you need?</p>"
        + "".join("<button type=\"button\" class=\"opt{}\" data-step=\"1\" data-v=\"{}\"{}>{}</button>"
                  .format(" sel" if i == 0 else "", esc(c), " data-def=\"1\"" if i == 0 else "", esc(c))
                  for i, c in enumerate(CATEGORIES)) +
        "<p><b>Step 2:</b> Move-in time?</p>"
        + "".join("<button type=\"button\" class=\"opt{}\" data-step=\"2\" data-v=\"{}\"{}>{}</button>"
                  .format(" sel" if i == 0 else "", t, " data-def=\"1\"" if i == 0 else "", t)
                  for i, t in enumerate(["Immediate", "This Week", "Next Month"])) +
        "<p><a class=\"btn wa\" id=\"lead-link\" href=\"https://wa.me/{}\">💬 Send My Requirement on WhatsApp</a></p></section>"
        .format(DEFAULT_PHONE))

    p.append(
        "<section class=\"card sponsor\" id=\"sponsor-box\"><h2>⚠ ONLY 1 EXCLUSIVE SPOT LEFT FOR {loc}</h2>"
        "<p>Indore ke PG/Hostel owners: <b>{loc} ke saare 200 pages ka monopoly</b> aapke naam. Direct student &amp; IT leads "
        "seedha WhatsApp par, <b>zero commission</b>. Pehle aao, pehle pao!</p>"
        "<a class=\"btn warn\" id=\"claim-btn\" href=\"https://wa.me/{ph}\">🔥 Claim {loc} Exclusive Spot</a></section>"
        .format(loc=esc(loc), ph=DEFAULT_PHONE))

    p.append(
        "<section class=\"card\"><h2>Direct Owner vs Broker</h2><div style=\"overflow-x:auto\"><table>"
        "<tr><th>Point</th><th>Direct Owner (Us)</th><th>Typical Broker</th></tr>"
        "<tr><td>Brokerage</td><td>₹0</td><td>15 days to 1 month rent</td></tr>"
        "<tr><td>Mess food hygiene</td><td>Kitchen visible, menu shared upfront</td><td>Rarely disclosed</td></tr>"
        "<tr><td>Owner verification</td><td>Direct call, ID &amp; property check</td><td>Middleman only</td></tr></table></div>"
        "<h2 style=\"margin-top:14px\">✅ 3-Point Safety Checklist</h2><ul class=\"chk\">"
        "<li><b>Police Verification &amp; ID</b> – confirm the owner follows tenant verification norms.</li>"
        "<li><b>Written Mess &amp; Refund Policy</b> – get deposit refund and notice terms in writing.</li>"
        "<li><b>Physical / Video Room Inspection</b> – see the exact room, washroom and kitchen before paying.</li></ul></section>")

    p.append(
        "<section class=\"card\"><h2>🎁 Unlock VIP Coupon</h2><p>Share this Indore PG rate guide in your WhatsApp groups to unlock "
        "<b>{c}</b> – Zero Brokerage + ₹500 First-Month Discount.</p>"
        "<button type=\"button\" class=\"btn wa\" id=\"share-btn\">📤 Share on WhatsApp Groups to Unlock</button>"
        "<div class=\"coupon\" id=\"coupon-box\"></div></section>".format(c=VIP_COUPON))

    p.append("<section class=\"card\"><h2>More Hostels &amp; PGs in and around {}</h2>".format(esc(loc)))
    if same:
        p.append("<h3>In {}</h3>".format(esc(loc)) + link_list(same))
    if near:
        p.append("<h3>Nearby Localities</h3>" + link_list(near))
    p.append("<p><a href=\"/{}/\">All PGs &amp; Hostels in {} →</a> · <a href=\"/pincode-{}/\">PIN {} listings →</a></p></section>"
             .format(esc(r["lslug"]), esc(loc), esc(pin), esc(pin)))
    p.append("</main>" + sticky_bar() + footer())
    return "".join(p)


def hub_page(title, h1, desc, canonical, crumbs, rows, intro, extra=""):
    schema = ("<script type=\"application/ld+json\">" + jsonld({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": canonical,
        "description": desc}) + "</script>")
    p = [head(title, desc, canonical, schema), "<body data-loc=\"" + esc(extra) + "\" data-locslug=\"" + esc(extra) + "\">", top_bar(),
         "<main class=\"wrap\"><nav class=\"crumbs\">" + crumbs + "</nav>",
         "<h1>" + esc(h1) + "</h1><span class=\"badge\">🟢 Updated: " + TODAY_HUMAN + "</span>"
         "<span class=\"badge\">✔ Verified</span>",
         "<section class=\"card quick\"><p>" + intro + "</p>"
         "<a class=\"btn wa wa-link\" href=\"https://wa.me/" + DEFAULT_PHONE + "\">💬 WhatsApp</a> "
         "<a class=\"btn call tel-link\" href=\"tel:+" + DEFAULT_PHONE + "\">📞 Call " + DISPLAY_PHONE + "</a></section>",
         "<section class=\"card\"><h2>" + str(len(rows)) + " Listings</h2>" + link_list(rows) + "</section>",
         "</main>", sticky_bar(), footer()]
    return "".join(p)


def home_page(locs, pins):
    url = SITE_URL + "/"
    desc = ("Find verified PG, hostels, co-living and 1RK rooms in {}, {}. Rent {}. Zero brokerage, direct owners. "
            "Call or WhatsApp {}.".format(CITY_NAME, STATE_NAME, RENT_RANGE_TEXT, DISPLAY_PHONE))
    schema = (
        "<script type=\"application/ld+json\">" + jsonld({
            "@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": url,
            "potentialAction": {"@type": "SearchAction", "target": url + "?q={q}", "query-input": "required name=q"}}) + "</script>"
        "<script type=\"application/ld+json\">" + jsonld({
            "@context": "https://schema.org", "@type": "LocalBusiness", "name": SITE_NAME, "url": url,
            "telephone": "+" + DEFAULT_PHONE, "areaServed": CITY_NAME,
            "address": {"@type": "PostalAddress", "addressLocality": CITY_NAME, "addressRegion": STATE_NAME, "addressCountry": "IN"}}) + "</script>")
    p = [head(SITE_NAME, desc, url, schema), "<body data-loc=\"Indore\" data-locslug=\"\">", top_bar()]
    p.append("<div class=\"hero\"><div class=\"wrap\"><h1>PG, Hostels &amp; Rooms in Indore</h1>"
             "<p>Rent from <b>" + RENT_RANGE_TEXT + "</b> · Zero brokerage · Direct owners</p>"
             "<input id=\"search\" type=\"search\" placeholder=\"🔍 Search locality or pincode (e.g. Vijay Nagar, 452010)\" autocomplete=\"off\">"
             "<p style=\"margin-top:12px\"><a class=\"btn call tel-link\" href=\"tel:+" + DEFAULT_PHONE + "\">📞 Call " + DISPLAY_PHONE + "</a> "
             "<a class=\"btn wa wa-link\" href=\"https://wa.me/" + DEFAULT_PHONE + "\">💬 WhatsApp Now</a></p>"
             "<span class=\"badge\">🟢 Updated: " + TODAY_HUMAN + "</span></div></div>")
    p.append("<main class=\"wrap\">")
    p.append("<section class=\"card\"><h2>Top PG Categories</h2><div class=\"grid\">" +
             "".join("<a href=\"https://wa.me/{}?text={}\">{}</a>".format(DEFAULT_PHONE, c.replace(" ", "%20"), esc(c)) for c in CATEGORIES) +
             "</div></section>")
    p.append("<section class=\"card\"><h2>" + str(len(locs)) + " Indore Localities</h2><div class=\"grid\">" +
             "".join("<a data-q=\"{}\" href=\"/{}/\">{} <small>({})</small></a>".format(
                 esc((l["name"] + " " + l["slug"]).lower()), esc(l["slug"]), esc(l["name"]), l["count"]) for l in locs) +
             "</div></section>")
    p.append("<section class=\"card\"><h2>" + str(len(pins)) + " Pincode Areas</h2><div class=\"grid\">" +
             "".join("<a data-q=\"{}\" href=\"/pincode-{}/\">PIN {} <small>({})</small></a>".format(
                 esc(pn), esc(pn), esc(pn), c) for pn, c in pins) + "</div></section>")
    if SISTER_PORTALS:
        p.append("<section class=\"card\"><h2>Our Other City Portals</h2><div class=\"grid\">" +
                 "".join("<a href=\"{}\" rel=\"noopener\">{}</a>".format(esc(u), esc(t)) for t, u in SISTER_PORTALS) +
                 "</div></section>")
    p.append("</main>" + sticky_bar() + footer())
    return "".join(p)


# ----------------------------------------------------------------------------
# DATA LOADING
# ----------------------------------------------------------------------------
def load_rows():
    if not os.path.exists(CSV_FILE):
        raise SystemExit("ERROR: {} not found next to build.py".format(CSV_FILE))
    raw = []
    with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw.append({(k or "").strip().lower().replace(" ", "_"): v for k, v in row.items()})

    rows, seen = [], set()
    for i, r in enumerate(raw):
        loc = pick(r, ["locality", "area"], "Indore")
        lslug = slugify(pick(r, ["locality_slug"], loc)) or "indore"
        name = pick(r, ["name", "title", "pg_name", "hostel_name"], "PG in " + loc)
        service = pick(r, ["service", "category", "type", "service_name"], "PG & Hostel")
        pmin = to_int(pick(r, ["price_min", "min_price"]), 3500)
        pmax = to_int(pick(r, ["price_max", "max_price"]), 22000)
        if pmax <= pmin:
            pmax = pmin + 1000
        rows.append({
            "i": i, "locality": loc, "lslug": lslug, "name": name, "service": service,
            "pincode": "".join(c for c in pick(r, ["pincode", "pin", "pin_code"], "452001") if c.isdigit()) or "452001",
            "landmark": pick(r, ["landmark"], loc),
            "pmin": pmin, "pmax": pmax,
            "turn": pick(r, ["turnaround", "response_time"], "Same-day visit available"),
            "slug": slugify(pick(r, ["slug"], name + " " + loc)),
        })

    # reserved folder names: locality slugs, pincode- prefix, assets
    reserved = {"assets", "sitemap", "robots"} | {r["lslug"] for r in rows}
    for r in rows:
        base = r["slug"] or "listing-{}".format(r["i"])
        slug, n = base, 2
        while slug in seen or slug in reserved or slug.startswith("pincode-"):
            slug = "{}-{}".format(base, n)
            n += 1
        seen.add(slug)
        r["slug"] = slug
    return rows


# ----------------------------------------------------------------------------
# MAIN BUILD
# ----------------------------------------------------------------------------
def build():
    rows = load_rows()
    by_loc = collections.OrderedDict()
    by_pin = collections.OrderedDict()
    for r in rows:
        by_loc.setdefault(r["lslug"], []).append(r)
        by_pin.setdefault(r["pincode"], []).append(r)
    loc_keys = list(by_loc.keys())

    os.makedirs(DIST, exist_ok=True)
    write(os.path.join(DIST, "assets", "style.css"), CSS.strip())
    write(os.path.join(DIST, "assets", "app.js"), APP_JS.strip())
    sp_path = os.path.join(DIST, "assets", "sponsors.js")
    if not os.path.exists(sp_path):  # never overwrite live sponsor edits
        write(sp_path, SPONSORS_JS)

    urls = [SITE_URL + "/"]

    # Landing pages
    for lk in loc_keys:
        group = by_loc[lk]
        n = len(group)
        li = loc_keys.index(lk)
        for p_idx, r in enumerate(group):
            same = [group[(p_idx + k) % n] for k in range(1, 5)] if n > 1 else []
            seen_same, same_u = set(), []
            for s in same:
                if s["slug"] != r["slug"] and s["slug"] not in seen_same:
                    seen_same.add(s["slug"])
                    same_u.append(s)
            near = []
            if len(loc_keys) > 1:
                for k in range(1, 5):
                    other = by_loc[loc_keys[(li + k) % len(loc_keys)]]
                    if other is not group:
                        near.append(other[p_idx % len(other)])
            write(os.path.join(DIST, r["slug"], "index.html"), landing_page(r, same_u, near))

    # Locality hubs
    locs_meta = []
    for lk in loc_keys:
        group = by_loc[lk]
        loc = group[0]["locality"]
        pr_min = min(r["pmin"] for r in group)
        pr_max = max(r["pmax"] for r in group)
        pins = sorted({r["pincode"] for r in group})
        canonical = SITE_URL + "/" + lk + "/"
        write(os.path.join(DIST, lk, "index.html"), hub_page(
            "PG & Hostels in {}, {} – {} Verified Listings".format(loc, CITY_NAME, len(group)),
            "PG & Hostels in {}, {}".format(loc, CITY_NAME),
            "{} verified PG, hostels and rooms in {}, {} from ₹{:,} to ₹{:,} per month. Zero brokerage. Call {}.".format(
                len(group), loc, CITY_NAME, pr_min, pr_max, DISPLAY_PHONE),
            canonical,
            "<a href=\"/\">Home</a> › <span>" + esc(loc) + "</span>",
            group,
            "Browse <b>{}</b> verified PG, hostel and room listings in <b>{}</b> (PIN {}). Rent: <b>₹{:,} to ₹{:,} / month</b>. "
            "Zero brokerage, direct owners.".format(len(group), esc(loc), esc(", ".join(pins)), pr_min, pr_max),
            extra=lk))
        urls.append(canonical)
        locs_meta.append({"slug": lk, "name": loc, "count": len(group)})

    # Pincode hubs
    pins_meta = []
    for pn, group in by_pin.items():
        canonical = SITE_URL + "/pincode-" + pn + "/"
        pr_min = min(r["pmin"] for r in group)
        pr_max = max(r["pmax"] for r in group)
        areas = sorted({r["locality"] for r in group})
        write(os.path.join(DIST, "pincode-" + pn, "index.html"), hub_page(
            "PG & Hostels in PIN {}, {} – {} Listings".format(pn, CITY_NAME, len(group)),
            "PG & Hostels in Pincode {}, {}".format(pn, CITY_NAME),
            "{} PG, hostel and room listings in PIN {} ({}), {}. From ₹{:,} to ₹{:,} per month. Call {}.".format(
                len(group), pn, ", ".join(areas[:3]), CITY_NAME, pr_min, pr_max, DISPLAY_PHONE),
            canonical,
            "<a href=\"/\">Home</a> › <span>PIN " + esc(pn) + "</span>",
            group,
            "All <b>{}</b> listings in PIN <b>{}</b> covering {}. Rent <b>₹{:,} to ₹{:,} / month</b>.".format(
                len(group), esc(pn), esc(", ".join(areas[:6])), pr_min, pr_max)))
        urls.append(canonical)
        pins_meta.append((pn, len(group)))

    # Landing URLs go after hubs (homepage + hubs + landing pages)
    for r in rows:
        urls.append(SITE_URL + "/" + r["slug"] + "/")

    write(os.path.join(DIST, "index.html"), home_page(locs_meta, pins_meta))

    # Sitemaps: exact chunks of 1,000 URLs
    total_maps = int(math.ceil(len(urls) / float(URLS_PER_SITEMAP)))
    for n in range(total_maps):
        chunk = urls[n * URLS_PER_SITEMAP:(n + 1) * URLS_PER_SITEMAP]
        body = "".join("<url><loc>{}</loc><lastmod>{}</lastmod></url>".format(esc(u), TODAY_ISO) for u in chunk)
        write(os.path.join(DIST, "sitemap-{}.xml".format(n + 1)),
              "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
              "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">" + body + "</urlset>")
    idx = "".join("<sitemap><loc>{}/sitemap-{}.xml</loc><lastmod>{}</lastmod></sitemap>".format(SITE_URL, n + 1, TODAY_ISO)
                  for n in range(total_maps))
    write(os.path.join(DIST, "sitemap.xml"),
          "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
          "<sitemapindex xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">" + idx + "</sitemapindex>")
    write(os.path.join(DIST, "robots.txt"),
          "User-agent: *\nAllow: /\nSitemap: " + SITE_URL + "/sitemap.xml\n")

    print("Build complete -> {}/".format(DIST))
    print("  Landing pages : {}".format(len(rows)))
    print("  Locality hubs : {}".format(len(locs_meta)))
    print("  Pincode hubs  : {}".format(len(pins_meta)))
    print("  Sitemap URLs  : {} in {} files (+ sitemap.xml index)".format(len(urls), total_maps))


if __name__ == "__main__":
    build()

# GOOGLE SITE VERIFICATION INJECTION

from pathlib import Path as P; import re; [(f.write_text(re.sub(r"</head\s*>", "<meta name=\"google-site-verification\" content=\"vapOlUCjYEmE4uCMUSw-0E497a62HAEgCA4bNFUZtkk\" />\n</head>", f.read_text(), count=1, flags=re.I), encoding="utf-8")) for f in P("dist").rglob("*.html") if "vapOlUCjYEmE4uCMUSw-0E497a62HAEgCA4bNFUZtkk" not in f.read_text()]
