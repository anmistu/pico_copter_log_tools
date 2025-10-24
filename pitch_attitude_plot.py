
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

df = pd.read_csv('converted_output.csv')

time = df['time']
angle = df['angle.y']
target = df['theta_ref.y']
error = df['theta_ref_err.y']

window_size = 50
smoothed_angle = angle.rolling(window=window_size, center=True).mean()
smoothed_target = target.rolling(window=window_size, center=True).mean()

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

# 上段：角度と目標角度
ax1.plot(time.values, smoothed_angle.values, label='input angle', color='red')
ax1.plot(time.values, smoothed_target.values, label='Target angle', color='green', linestyle='--')
ax1.set_title('Pitch Attitude Control')
ax1.set_ylabel('Angle [deg]')
ax1.legend()
ax1.grid(True)

# 下段：角度誤差
ax2.plot(time.values, error.values, label='Error', color='blue')
ax2.set_xlabel('Time [s]')
ax2.set_ylabel('Angle Error [deg]')
ax2.set_title('Pitch Angle Error')
ax2.grid(True)

plt.tight_layout()
plt.savefig('pitch_attitude_plot.png', dpi=300)
plt.show()
