# Thin wrapper kept for backward compatibility: the figure code lives in
# src/plot_thresholds.py.   runfile("plot_thresholds.py", wdir=os.getcwd())
from src.plot_thresholds import plot_thresholds

if __name__ == "__main__":
    plot_thresholds()
