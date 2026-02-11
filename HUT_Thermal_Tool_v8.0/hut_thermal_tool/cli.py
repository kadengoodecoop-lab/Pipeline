"""Command-line interface entry point for HUT Thermal Tool"""

from .thermal_pipeline import main as pipeline_main


def main():
    """CLI entry point"""
    pipeline_main()


if __name__ == '__main__':
    main()
