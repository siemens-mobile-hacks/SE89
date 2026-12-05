# README comparison (tools/readme_images.py) for EL71-UI flashes on siemens-s68: SE89_initial.bin
# and SE89 builds. readme_s68.txt takes the same shots on S68v52_en.bin. Every walk starts and ends
# at idle; never press f4 at idle (it switches the phone off). No softkey or joystick shortcuts at
# idle: they differ between the phones.
# Main menu grid, opened on Messages: Contacts Callrecords Internet / Camera Messages Organiser /
# Games Mediaplayer Alarmclock / Extras Mystuff Settings.
sleep 26
shot idle
key kp_enter
sleep 1
shot menu
key kp_enter
sleep 1
shot messages
# Create new > SMS; the input language is set to English on a one-letter text (Options > Text edit
# menu > Input language), which the right softkey (<C) then deletes; "hi there" in multitap.
key kp_enter kp_enter
sleep 2
key 2
sleep 2
key f1
sleep 1
key up up kp_enter
sleep 1
key down down down kp_enter
sleep 1
key down kp_enter
sleep 1
key f2
sleep 1
key 4 4
sleep 1.5
key 4 4 4 1 8 4 4 3 3 7 7 7 3 3
sleep 2
shot sms
key f1
sleep 1
shot options
key f2
sleep 1
key kp_multiply
sleep 1
shot symbols
key f2
sleep 1
key f4
sleep 1
shot query
# "No" to saving the draft goes back to idle
key f2
sleep 2
key 0 1 2 3 4 5 6 7 8 9
sleep 1
shot dialer
key f4
sleep 2
key kp_enter up left kp_enter
sleep 3
key kp_enter
sleep 3
shot contact
key f4
sleep 2
key kp_enter right kp_enter
sleep 2
key kp_enter
sleep 3
shot calendar
key kp_enter
sleep 2
shot day
key f4
sleep 2
key kp_enter down right kp_enter
sleep 3
shot alarm
key f4
sleep 2
key kp_enter down down kp_enter
sleep 3
shot mystuff
# Sounds > Ringtones, play the first one
key kp_enter
sleep 2
key down kp_enter
sleep 2
key kp_enter
sleep 3
shot player
key f2
sleep 1
key f4
sleep 2
key kp_enter down down right kp_enter
sleep 1
shot settings
key down down kp_enter
sleep 2
shot themes
key f4
sleep 2
