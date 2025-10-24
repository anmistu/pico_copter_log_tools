import pandas as pd
import matplotlib.pyplot as plt

# CSVファイルの読み込み
data = pd.read_csv('converted_output.csv')

# 不要な列があれば削除
if 'Unnamed: 39' in data.columns:
    data = data.drop(columns=['Unnamed: 39'])

# 時間軸
time = data['time']

# ===== 姿勢制御誤差（angle_control） =====
phi = data['Phi']
theta = data['Theta']
psi = data['Psi']
phi_ref = data['Phi_ref']
theta_ref = data['Theta_ref']
psi_ref = data['Psi_ref']

phi_err = phi_ref - phi
theta_err = theta_ref - theta
psi_err = psi_ref - psi

# ===== 角速度制御誤差（rate_control） =====
p_ref = data['Pref']
q_ref = data['Qref']
r_ref = data['Rref']
p_rate = data['Wp']
q_rate = data['Wq']
r_rate = data['Wr']

p_err = p_ref - p_rate
q_err = q_ref - q_rate
r_err = r_ref - r_rate

# グラフ描画
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

# 姿勢制御誤差
ax1.plot(time.values, phi_err.values, label='phi error (roll)', color='blue')
ax1.plot(time.values, theta_err.values, label='theta error (pitch)', color='green')
ax1.plot(time.values, psi_err.values, label='psi error (yaw)', color='red')
ax1.set_ylabel("Angle Error")
ax1.set_title("Attitude Control Errors (angle_control)")
ax2.set_ylim(-1, 1)
ax1.grid(True)
ax1.legend()

# 角速度誤差
ax2.plot(time.values, p_err.values, label='p error (roll rate)', color='blue')
ax2.plot(time.values, q_err.values, label='q error (pitch rate)', color='green')
ax2.plot(time.values, r_err.values, label='r error (yaw rate)', color='red')
ax2.set_xlabel("Time [s]")
ax2.set_ylabel("Rate Error")
ax2.set_title("Rate Control Errors (rate_control)")
ax2.set_ylim(-1, 1)
ax2.grid(True)
ax2.legend()

plt.tight_layout()
plt.savefig('control_error_plot_v2.png', dpi=300)
plt.show()
