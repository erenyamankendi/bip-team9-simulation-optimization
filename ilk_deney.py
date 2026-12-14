en_iyi_hiz = 28.180       # Deney 16, parça/saat
deney_hizi = 27.749       # Deney 28, parça/saat
esik = 0.98 * en_iyi_hiz

print(f"Üretim eşiği: {esik:.3f} parça/saat")

if deney_hizi >= esik:
    print("Bu deney WIP karşılaştırmasına girer.")
else:
    print("Bu deney üretim eşiğinin altında kalır.")