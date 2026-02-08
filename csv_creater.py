import csv
import os

# ヘッダーを必要に応じて変更してください
HEADER = [
    "time","tof_status",
    "g_alt_hold","g_tof_valid","g_alt_u_v","g_cmd_duty","g_preset_mode","ina_vbus_raw",
    "vbus_filt","vcomp","warm","crit","sag","roll_err","pitch_err","yaw_err","follow_on","follow_fresh",
    "follow_depth_m","FOLLOW_DISTANCE_M","e_pos_follow","dx_px","ex_dx","rx_hz"
]

def convert_log_to_csv(input_file, output_file, skip_lines=0, delete_after=False):
    with open(input_file, 'r') as f_in, open(output_file, 'w', newline='') as f_out:
        writer = csv.writer(f_out)
        writer.writerow(HEADER)

        for i, line in enumerate(f_in):
            if i < skip_lines:
                continue  # スキップ行（ヘッダーや不要行）

            parts = line.strip().split()
            if len(parts) == len(HEADER):
                try:
                    # 数値であることを確認
                    float_parts = [float(p) for p in parts]
                    writer.writerow(float_parts)
                except ValueError:
                    continue  # 数値変換できない行は無視

    if delete_after:
        try:
            os.remove(input_file)
            print(f"削除完了: {input_file}")
        except Exception as e:
            print(f"削除失敗: {input_file}, 理由: {e}")

# 使用例
convert_log_to_csv('pid_log.txt', 'converted_output.csv', skip_lines=0, delete_after=True)
