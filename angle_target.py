import pandas as pd
import matplotlib.pyplot as plt

# CSVファイルの読み込み
data = pd.read_csv('converted_output.csv')

# 時間軸
time = data['time']

# 姿勢角度：目標値 vs 現在値
phi     = data['Phi']
phi_ref = data['Phi_ref']

theta     = data['Theta']
theta_ref = data['Theta_ref']

psi     = data['Psi']
psi_ref = data['Psi_ref']

# グラフ描画
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 10), sharex=True)

# Roll (phi)
ax1.plot(time.values, phi.values, label='phi (current)', color='blue')
ax1.plot(time.values, phi_ref.values, label='phi_ref (target)', color='red', linestyle='--')
ax1.set_ylabel("Roll [rad]")
ax1.set_title("Phi (Roll) Target vs Current")
ax1.set_ylim(-1, 1)
ax1.legend()
ax1.grid(True)

# Pitch (theta)
ax2.plot(time.values, theta.values, label='theta (current)', color='green')
ax2.plot(time.values, theta_ref.values, label='theta_ref (target)', color='orange', linestyle='--')
ax2.set_ylabel("Pitch [rad]")
ax2.set_title("Theta (Pitch) Target vs Current")
ax2.set_ylim(-1, 1)
ax2.legend()
ax2.grid(True)

# Yaw (psi)
ax3.plot(time.values, psi.values, label='psi (current)', color='purple')
ax3.plot(time.values, psi_ref.values, label='psi_ref (target)', color='brown', linestyle='--')
ax3.set_xlabel("Time [s]")
ax3.set_ylabel("Yaw [rad]")
ax3.set_title("Psi (Yaw) Target vs Current")
ax3.set_ylim(-1, 1)
ax3.legend()
ax3.grid(True)

plt.tight_layout()
plt.savefig('angle_target_vs_current.png', dpi=300)
plt.show()
