from tools import search_providers, get_slots

print(search_providers("AC Repair", "DHA"))
print(search_providers("pizza", "DHA"))
print(search_providers("AC Repair", "Mars"))
r = search_providers("AC Repair", "DHA")
if r["ok"]:
    print(get_slots(r["providers"][0]["provider_id"]))
print(get_slots("P9999"))