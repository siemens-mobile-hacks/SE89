# README comparison (tools/readme_images.py) for EL71-UI flashes on siemens-s68: SE89_initial.bin
# and SE89 builds. Idle, main menu, Messages, calendar month, Settings.
sleep 26
shot 1_idle
key kp_enter
sleep 1
shot 2_menu
key kp_enter
sleep 1
shot 3_messages
key f4
sleep 1
key kp_enter right kp_enter
sleep 2
key kp_enter
sleep 3
shot 4_calendar
key f4
sleep 1
key kp_enter down down right kp_enter
sleep 1
shot 5_settings
