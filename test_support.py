from tools import search_policy, lookup_booking, create_ticket

print(search_policy("provider did not arrive, I want a refund"))
print(search_policy("xyzxyz"))
print(lookup_booking("B000484"))      # in the xlsx file
print(lookup_booking("B001995"))      # only in bookings.csv
print(lookup_booking("B999999"))      # does not exist
print(create_ticket("B001995", "Plumber never arrived", "High"))
print(create_ticket("B001995", "", "High"))