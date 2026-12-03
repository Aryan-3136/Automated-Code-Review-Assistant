"""Run the corrected experiments and leave existing reviewer data intact."""
from research import change_tasks, evaluate, label_kit, manifest, sensitivity, timing, tool_comparison


def main():
    for module in (manifest, evaluate, change_tasks, tool_comparison, sensitivity, timing, label_kit):
        print('==', module.__name__)
        module.run()
    print('Done. Results are in research/results/.')


if __name__ == '__main__':
    main()
