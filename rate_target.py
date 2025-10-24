import pandas as pd
import matplotlib.pyplot as plt

# CSVファイルの読み込み
data = pd.read_csv('converted_output.csv')

# 時間軸
time = data['time']

# 角速度：目標値 vs 現在値
p_rate     = data['Wp']
p_rate_ref = data['Pref']

q_rate     = data['Wq']
q_rate_ref = data['Qref']

r_rate     = data['Wr']
r_rate_ref = data['Rref']

# グラフ描画
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 10), sharex=True)

# Roll rate (p)
ax1.plot(time.values, p_rate.values, label='p (current)', color='blue')
ax1.plot(time.values, p_rate_ref.values, label='p_ref (target)', color='red', linestyle='--')
ax1.set_ylabel("Roll Rate [rad/s]")
ax1.set_title("p (Roll Rate) Target vs Current")
ax1.set_ylim(-1, 1)
ax1.legend()
ax1.grid(True)

# Pitch rate (q)
ax2.plot(time.values, q_rate.values, label='q (current)', color='green')
ax2.plot(time.values, q_rate_ref.values, label='q_ref (target)', color='orange', linestyle='--')
ax2.set_ylabel("Pitch Rate [rad/s]")
ax2.set_title("q (Pitch Rate) Target vs Current")
ax2.set_ylim(-1, 1)
ax2.legend()
ax2.grid(True)

# Yaw rate (r)
ax3.plot(time.values, r_rate.values, label='r (current)', color='purple')
ax3.plot(time.values, r_rate_ref.values, label='r_ref (target)', color='brown', linestyle='--')
ax3.set_xlabel("Time [s]")
ax3.set_ylabel("Yaw Rate [rad/s]")
ax3.set_title("r (Yaw Rate) Target vs Current")
ax3.set_ylim(-1, 1)
ax3.legend()
ax3.grid(True)

plt.tight_layout()
plt.savefig('rate_target_vs_current.png', dpi=300)
plt.show()
