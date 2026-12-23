class TaskNotFoundError(Exception):
    pass


class NodeNotFoundError(Exception):
    pass


class InvalidTransitionError(Exception):
    pass


class GpuCountTooLargeError(Exception):
    pass
