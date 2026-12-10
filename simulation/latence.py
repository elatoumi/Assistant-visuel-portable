"""Peut-on tenir l'objectif O2 (latence <= 300 ms) ? Calcul du pire cas.

Chaîne du cahier des charges : caméra -> Raspberry Pi -> liaison -> ESP32 -> vote -> alerte
"""
IMAGE = 64 * 64 * 3            # 12 288 octets par image
PRETRAITEMENT = 10             # ms sur le Raspberry Pi   (hypothèse)
INFERENCE = 60                 # ms sur l'ESP32           (hypothèse, à mesurer avec micros() en S5)


def latence(liaison, debit_bits, fps, vote_min):
    bits = IMAGE * (10 if liaison == "UART" else 8)      # UART : 10 bits envoyés par octet
    transfert = 1000 * bits / debit_bits
    periode = max(1000 / fps, transfert, INFERENCE)      # le maillon le plus lent impose le rythme
    # pire cas : l'obstacle apparaît juste après une image, puis il faut vote_min images concordantes
    return transfert, vote_min * periode + PRETRAITEMENT + transfert + INFERENCE


if __name__ == "__main__":
    print(f"{'liaison':<16}{'images/s':>9}{'vote':>7}{'transfert':>12}{'pire cas':>11}   O2 <= 300 ms")
    for nom, l, b in [("UART 115200", "UART", 115200), ("UART 921600", "UART", 921600), ("SPI 10 MHz", "SPI", 10e6)]:
        for fps, v, n in [(5, 2, "2/3"), (10, 2, "2/3"), (10, 3, "3/3")]:
            t, p = latence(l, b, fps, v)
            print(f"{nom:<16}{fps:>9}{n:>7}{t:>9.0f} ms{p:>8.0f} ms   {'OK' if p <= 300 else 'NON'}")
    print("\nRéflexe HC-SR04 seul (sans caméra) : une mesure toutes les 60 ms, donc alerte en 120 ms environ.")
