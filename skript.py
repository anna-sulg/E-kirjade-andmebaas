import json
import re
import subprocess
import os
import csv

# Failide asukohad ja nimed
andmebaas = "kirjad.json"
logid = "rspamd.log"
tulemused = "tulemused.csv"

# JSON-andmebaasi lugemine
try:
    with open(andmebaas, 'r', encoding='utf-8') as fail:
        andmed = json.load(fail)
except FileNotFoundError:
    print("Viga: Andmebaasi faili ei leitud")
    exit()
except json.JSONDecodeError:
    print("Viga: JSON-formaat on vigane")      
    exit()                                                                                                          

# CSV-faili ettevalmistamine ja päise lisamine
fail_olemas = os.path.exists(tulemused)

with open(tulemused, mode='a', newline='', encoding='utf-8') as csv_fail:
    writer = csv.writer(csv_fail)
    
    if not fail_olemas:
        writer.writerow(["Tüüp", "Teema", "Keha", "Üldine skoor", "GPT skoor", "Hinnang"])

    # Testkirjade saatmine ja skooride analüüs
    for kiri in andmed:
        tyyp = kiri.get("tyyp", "N/A")
        teema = kiri.get("teema", "N/A")
        keha = kiri.get("keha", "")

        # Kirja saatmine kohalikku postkasti subprocessi abil
        try:
            subprocess.run(
                ['mutt', '-s', teema, "eve"],
                input=keha,
                encoding='utf-8',
                check=True
            )
            print(f"E-mail '{teema}' edastatud.")
        except subprocess.CalledProcessError as e:
            print(f"Viga saatmisel: {e}")
            continue

        # Logifailist skooride eraldamine regulaaravaldistega
        rspamd_skoor = "N/A"
        gpt_skoor = "N/A"
        hinnang = "OK"

        try:
            if os.path.exists(logid):
                with open(logid, 'r', encoding='utf-8') as fail:
                    for rida in fail:
                        if "rspamd_task_write_log" in rida:
                            # Üldise Rspamd skoori tuvastamine
                            rspamd_match = re.search(r'\[(-?\d+\.\d+)/-?\d+\.\d+\]', rida)
                            if rspamd_match:
                                rspamd_skoor = rspamd_match.group(1)

                            # GPT-pistikmooduli spetsiifilise skoori tuvastamine
                            gpt_match = re.search(r'GPT_(?:SPAM|HAM)\(.*?\)\{(-?\d*\.?\d+);?\}', rida)
                            if gpt_match:
                                gpt_skoor = gpt_match.group(1)
                
                # Klassifitseerimise täpsuse kontroll (FN/FP tuvastamine)
                if gpt_skoor != "N/A":
                    skoor_num = float(gpt_skoor)
                    if tyyp == "spam" and skoor_num < 0.5:
                        hinnang = "FN" # False Negative
                    elif tyyp == "ham" and skoor_num >= 0.5:
                        hinnang = "FP" # False Positive

                print(f"Skoorid leitud: Üldine={rspamd_skoor}, GPT={gpt_skoor}")
            else:
                print(f"Hoiatus: Logifaili {logid} ei leitud.")
        except Exception as e:
            print(f"Viga logi analüüsil: {e}")

        # Tulemuste salvestamine CSV-faili
        writer.writerow([tyyp, teema, keha, rspamd_skoor, gpt_skoor, hinnang])

print(f"Analüüs lõpetatud. Tulemused failis: {tulemused}")