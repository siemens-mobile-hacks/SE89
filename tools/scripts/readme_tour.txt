# README overview (tools/readme_images.py) of a plain SE89 build on siemens-s68: Standard theme
# screens, then SE89 Siemens Mobile (b*) and SE89 DeepBlue (c*) activated in Settings > Themes.
# Never f4 at idle: it switches the phone off.
sleep 26
shot a01_idle
key kp_enter
sleep 1
shot a02_menu
key kp_enter
sleep 1
shot a03_messages
key f4
sleep 1
key kp_enter up left kp_enter
sleep 3
shot a04_contacts
key f4
sleep 1
key kp_enter right kp_enter
sleep 2
shot a05_organiser
key kp_enter
sleep 3
shot a06_calendar
key f4
sleep 1
key kp_enter down down kp_enter
sleep 2
shot a07_mystuff
key f4
sleep 1
key 0 1 2 3 4 5 6 7 8 9
sleep 1
shot a08_dialer
key f4
sleep 1
key kp_enter down down right kp_enter
sleep 1
shot a09_settings
key down down kp_enter
sleep 2
shot a10_themes
key down down f1
sleep 3
key f1
sleep 40
shot b01_themes
key f4
sleep 2
shot b02_idle
key kp_enter
sleep 1
shot b03_menu
key kp_enter
sleep 1
shot b04_messages
key f4
sleep 1
key kp_enter down down right kp_enter down down kp_enter
sleep 2
shot b05_themes
key up f1
sleep 3
key f1
sleep 40
shot c01_themes
key f4
sleep 2
shot c02_idle
key kp_enter
sleep 1
shot c03_menu
key down down right kp_enter
sleep 1
shot c04_settings
