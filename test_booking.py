from tools import create_booking

print(create_booking("Ayesha Khan", "P0149", "2026-12-08 09:00"))   # should work
print(create_booking("Sara Ali", "P0149", "2026-12-08 09:00"))      # same slot again -> error
print(create_booking("Sara Ali", "P0149", "2026-12-08 10:00"))      # slot does not exist -> error
print(create_booking("Sara Ali", "P9999", "2026-12-08 09:00"))      # bad provider -> error