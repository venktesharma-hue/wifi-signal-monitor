# Signal monitor

Extract the folder and run Start.cmd on a Windows laptop with Python 3.10+ on your trusted home Wi-Fi. Open the printed local link on your phone while on that network. Keep the laptop still and browser visible. Stop with Ctrl+C. The unencrypted temporary link shares current signal readings, so keep it private.

The first 15 readings establish a median baseline and median absolute deviation. Balanced sensitivity uses the greater of four times that deviation and a minimum of 3 dB, 6 percentage points or one bar. Two consecutive deviations in the same direction trigger a signal event. Three normal samples clear it. Recalibrate after changing the setup.

Test with quiet and walking periods of the same duration. Count false alerts during quiet periods and missed walks. Flat readings cannot establish absence of motion. Coarse signal bars may never change during a walk. Wi-Fi interference and connection changes can cause false alerts. This page cannot detect nearby movement independently on GitHub Pages.
