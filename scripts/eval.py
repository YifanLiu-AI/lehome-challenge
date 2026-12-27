import multiprocessing

if multiprocessing.get_start_method() != "spawn":
    multiprocessing.set_start_method("spawn", force=True)

from isaaclab.app import AppLauncher
from robotrace.records import load_metadata, save_record

from .utils import common
from .utils.parser import setup_eval_parser
from .utils.common import launch_app_from_args
from lehome.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    """Main entry point for evaluation script."""
    parser = setup_eval_parser()
    AppLauncher.add_app_launcher_args(parser)
    args = parser.parse_args()
    try:
        metadata = load_metadata(args)
    except (TypeError, ValueError, OSError) as exc:
        parser.error(str(exc))
    simulation_app = launch_app_from_args(args)
    try:
        import lehome.tasks.bedroom
        from .utils.evaluation import eval

        if getattr(args, "headless", False):
            import os

            os.environ["LEHOME_DISABLE_KEYBOARD"] = "1"
        groups = eval(args, simulation_app)
        if metadata is not None:
            save_record(args, metadata, groups)
            logger.info(f"Saved evaluation summary to {args.result_json}")
    except Exception as e:
        logger.error(f"Error during evaluation: {e}")
        raise
    finally:
        common.close_app(simulation_app)


if __name__ == "__main__":
    main()
