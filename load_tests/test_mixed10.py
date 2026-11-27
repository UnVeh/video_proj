import time
import os
import psutil
import sys
import glob

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from km_analyzer import analyze_video, run_ai_analysis, km_to_meters

class LoadTester:
    def __init__(self):
        self.process = psutil.Process(os.getpid())
        
    def get_memory_usage(self):
        return self.process.memory_info().rss / (1024 ** 3)

if __name__ == '__main__':
    base_dir = os.path.dirname(__file__)
    black_dir = os.path.join(base_dir, 'videos_black')
    overlay_dir = os.path.join(base_dir, 'videos_overlay')
    
    # Ищем доступные видео
    black_videos = sorted(glob.glob(os.path.join(black_dir, "*.mp4"))) + sorted(glob.glob(os.path.join(black_dir, "*.avi")))
    overlay_videos = sorted(glob.glob(os.path.join(overlay_dir, "*.mp4"))) + sorted(glob.glob(os.path.join(overlay_dir, "*.avi")))
    
    if not black_videos or not overlay_videos:
        print("ОШИБКА: Недостаточно видео в папках videos_black или videos_overlay.")
        sys.exit(1)
        
    def get_videos(source_list, count):
        return [source_list[i % len(source_list)] for i in range(count)]

    test_name = "Смешанный тест: Шаг 10 (4 black + 4 overlay)"
    composition = "4 black + 4 overlay"
    video_files = get_videos(black_videos, 4) + get_videos(overlay_videos, 4)
    time_limit = 820

    print(f"\n=== Запуск {test_name} ===")
    print(f"Состав: {composition} ({len(video_files)} видео). Лимит времени: {time_limit} сек.")
    print(f"{'Видео':<40} | {'Время (факт)':<15} | {'Память (факт)':<15}")
    print("-" * 80)

    log_file_path = os.path.join(base_dir, f"load_test_mixed_10.log")
    
    tester = LoadTester()
    cumulative_analysis_time = 0.0
    peak_memory = 0.0

    with open(log_file_path, "w", encoding="utf-8") as log_file:
        for i, video_to_analyze in enumerate(video_files, 1):
            start_time = time.time()
            
            try:
                print(f"  Анализ {i}/{len(video_files)}: {os.path.basename(video_to_analyze)}...")
                start_km, end_km, error = analyze_video(video_to_analyze, direction="forward")
                
                if not error and start_km and end_km:
                    start_m = km_to_meters(start_km)
                    end_m = km_to_meters(end_km)
                    run_ai_analysis(video_to_analyze, start_km, end_km, start_m, end_m, direction="forward")
                else:
                    print(f"    [Предупреждение] Километраж не распознан: {error}")
            except Exception as e:
                print(f"    [Ошибка] При анализе {video_to_analyze}: {e}")
            
            current_time = time.time() - start_time
            cumulative_analysis_time += current_time
            
            end_mem = tester.get_memory_usage()
            if end_mem > peak_memory:
                peak_memory = end_mem
            
            print(f"  {os.path.basename(video_to_analyze)[:35]:<40} | {current_time:>6.1f} сек     | {end_mem:>4.2f} ГБ")
            log_file.write(f"Видео {i}: {os.path.basename(video_to_analyze)} | Время: {current_time:.1f} | Память: {end_mem:.2f}\n")

        # Итоговая проверка
        time_ok = cumulative_analysis_time <= time_limit
        mem_ok = peak_memory <= 8.0
        
        status = "ПРОЙДЕН" if (time_ok and mem_ok) else "НЕ ПРОЙДЕН"
        
        result_str = f"\nИТОГО: Время {cumulative_analysis_time:.1f} / {time_limit} сек | Память {peak_memory:.2f} / 8.0 ГБ | Статус: {status}"
        print(result_str)
        log_file.write(result_str + "\n")
        
        if not (time_ok and mem_ok):
            print("  [ОШИБКА] Превышен лимит времени или памяти!")