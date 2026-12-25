from app import update_blynk_virtual_pin

success = update_blynk_virtual_pin(
    "V21",
    "FLASK CONNECTED"
)

if success:
    print("Flask successfully connected to Blynk!")
else:
    print("Blynk connection failed. Check Flask logs.")