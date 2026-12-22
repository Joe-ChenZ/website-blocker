sudo cp chessguard.py /usr/local/bin/chessguard.py
sudo chmod 755 /usr/local/bin/chessguard.py
sudo cp chessguard.conf /etc/chessguard.conf
sudo cp chessguard.timer /etc/systemd/system/chessguard.timer
sudo cp chessguard.service /etc/systemd/system/chessguard.service

# enabling the timer
sudo systemctl enable --now chessguard.timer