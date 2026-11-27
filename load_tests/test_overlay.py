import time
import os
import psutil
import sys
import glob
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from km_analyzer import analyze_video, run_ai_analysis, km_to_meters

class LoadTester:
    def __init__(self):
        self.process = psutil.Process(os.getpid())
        
    def get_memory_usage(self):
        return self.process.memory_info().rss / (1024 ** 3)

    def run_series(self, series_name, available_fragments, limits):
        print(f"\n=== Запуск {series_name} ===")
        print(f"{'Кол-во':<7} | {'Время (факт/лимит)':<22} | {'Память (факт/лимит)':<22} | {'Результат':<10}")
        print("-" * 70)

        log_file_path = os.path.join(os.path.dirname(__file__), f"load_test_{series_name.replace(' ', '_')}.log")
        graph_file_path = os.path.join(os.path.dirname(__file__), f"load_test_{series_name.replace(' ', '_')}.png")
        
        x_videos = []
        y_times = []
        y_memories = []
        y_time_limits = []

        with open(log_file_path, "w", encoding="utf-8") as log_file:
            total_target = len(limits)
            cumulative_analysis_time = 0.0
            peak_memory = 0.0
            
            for count in range(1, total_target + 1):
                video_to_analyze = available_fragments[(count - 1) % len(available_fragments)]
                
                start_time = time.time()
                
                try:
                    print(f"  [{count}/{total_target}] Анализ {os.path.basename(video_to_analyze)}...")
                    
                    # Вызов анализа километража
                    start_km, end_km, error = analyze_video(video_to_analyze, direction="forward")
                    
                    if not error and start_km and end_km:
                        start_m = km_to_meters(start_km)
                        end_m = km_to_meters(end_km)
                        run_ai_analysis(video_to_analyze, start_km, end_km, start_m, end_m, direction="forward")
                    else:
                        print(f"    [Предупреждение] Километраж не распознан: {error}")
                        
                except Exception as e:
                    print(f"  Ошибка при анализе {video_to_analyze}: {e}")
                
                current_analysis_time = time.time() - start_time
                cumulative_analysis_time += current_analysis_time
                
                end_mem = self.get_memory_usage()
                if end_mem > peak_memory:
                    peak_memory = end_mem
                
                time_limit = limits[count-1]["time"]
                mem_limit = 8.0 
                
                time_ok = cumulative_analysis_time <= time_limit
                mem_ok = peak_memory <= mem_limit
                
                status = "ПРОЙДЕН" if (time_ok and mem_ok) else "НЕ ПРОЙДЕН"
                
                time_str = f"{cumulative_analysis_time:.1f} / {time_limit} сек"
                mem_str = f"{peak_memory:.2f} / {mem_limit} ГБ"
                result_str = f"{count:<7} | {time_str:<22} | {mem_str:<22} | {status:<10}"
                
                print(result_str)
                log_file.write(result_str + "\n")
                
                if not (time_ok and mem_ok):
                    error_msg = f"  [ОШИБКА] Превышен лимит!\n"
                    print(error_msg)
                    log_file.write(error_msg)
                
                x_videos.append(count)
                y_times.append(cumulative_analysis_time)
                y_memories.append(peak_memory)
                y_time_limits.append(time_limit)

        print("\nПостроение графика...")
        fig, ax1 = plt.subplots(figsize=(10, 6))

        color = 'tab:blue'
        ax1.set_xlabel('Количество проанализированных видео')
        ax1.set_ylabel('Время анализа (сек)', color=color)
        ax1.plot(x_videos, y_times, marker='o', color=color, label='Фактическое время')
        ax1.plot(x_videos, y_time_limits, linestyle='--', color='tab:cyan', label='Лимит времени')
        ax1.tick_params(axis='y', labelcolor=color)
        ax1.grid(True, linestyle='--', alpha=0.6)

        ax2 = ax1.twinx()  
        color = 'tab:red'
        ax2.set_ylabel('Память (ГБ)', color=color)
        ax2.plot(x_videos, y_memories, marker='s', color=color, label='Пиковая память')
        ax2.axhline(y=8.0, color='tab:orange', linestyle='--', label='Лимит памяти (8 ГБ)')
        ax2.tick_params(axis='y', labelcolor=color)

        lines_1, labels_1 = ax1.get_legend_handles_labels()
        lines_2, labels_2 = ax2.get_legend_handles_labels()
        ax1.legend(lines_1 + lines_2, labels_1 + labels_2, loc='upper left')

        plt.title(f'Нагрузочное тестирование: {series_name}')
        plt.xticks(x_videos)
        fig.tight_layout()
        
        plt.savefig(graph_file_path)
        print(f"График сохранен: {graph_file_path}")
        plt.close()

if __name__ == '__main__':
    base_dir = os.path.dirname(__file__)
    fragments_dir = os.path.join(base_dir, 'videos_overlay')
    
    if not os.path.exists(fragments_dir):
        print(f"ОШИБКА: Папка {fragments_dir} не найдена. Сначала запустите cut_overlay.py")
        sys.exit(1)

    video_files = sorted(glob.glob(os.path.join(fragments_dir, "*.mp4")))
    
    if not video_files:
        print(f"ОШИБКА: В папке {fragments_dir} нет .mp4 файлов.")
        sys.exit(1)
        
    print(f"Найдено {len(video_files)} фрагментов в videos_overlay. Используем их по кругу для 10 шагов.")

    limits_overlay = {
        0: {"time": 120},
        1: {"time": 240},
        2: {"time": 380},
        3: {"time": 510},
        4: {"time": 630},
        5: {"time": 750},
        6: {"time": 870},
        7: {"time": 1000},
        8: {"time": 1120},
        9: {"time": 1250},
    }
    
    tester = LoadTester()
    tester.run_series("Серия 2 (Overlay)", video_files, limits_overlay)