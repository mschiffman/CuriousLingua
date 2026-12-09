@echo off
rem New takes of the French kitchen and chores words, said with their article (une poubelle, un evier).
rem The old clips are moved aside, not deleted. Run once, listen, then delete this file.
cd /d "%~dp0"
echo This records 61 word clips again with ElevenLabs: about 756 characters.
echo Close this window to cancel.
pause
python -E tools\audio.py words fr/vocabulary/cuisine_hotspots --redo frigo.mp3 hotte.mp3 fenetre.mp3 micro_ondes.mp3 lave_vaisselle.mp3 evier.mp3 robinet.mp3 four.mp3 placard.mp3 tiroir.mp3 poubelle.mp3 tablier.mp3 courgette.mp3 couteau.mp3 pates.mp3 moulin_a_poivre.mp3 pain.mp3 assiettes.mp3 verres.mp3 citrons.mp3 passoire.mp3 rape.mp3 torchon.mp3 bloc_a_couteaux.mp3 eplucheur.mp3 fouet.mp3 louche.mp3 cuillere_en_bois.mp3 planche_a_decouper.mp3 casserole.mp3 poele.mp3 bouilloire.mp3 gant_de_cuisine.mp3 saladier.mp3 verre_doseur.mp3 tire_bouchon.mp3
python -E tools\audio.py words fr/vocabulary/menage_hotspots --redo tapis.mp3 lit.mp3 oreiller.mp3 machine_a_laver.mp3 chemise.mp3 etagere.mp3 plante.mp3 arrosoir.mp3 poubelle.mp3 serpilliere.mp3 aspirateur.mp3 balai.mp3 pelle_et_balayette.mp3 seau.mp3 eponge.mp3 plumeau.mp3 spray.mp3 gants_de_menage.mp3 fer_a_repasser.mp3 planche_a_repasser.mp3 panier_a_linge.mp3 etendoir.mp3 pinces_a_linge.mp3 sac_poubelle.mp3 chiffon.mp3
echo.
echo Listen to the clips Whisper marked, then upload:
echo   python -E tools\audio.py upload fr/vocabulary/cuisine_hotspots
echo.
echo Listen to the clips Whisper marked, then upload:
echo   python -E tools\audio.py upload fr/vocabulary/menage_hotspots
pause
