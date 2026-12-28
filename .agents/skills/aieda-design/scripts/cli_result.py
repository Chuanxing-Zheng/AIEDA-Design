"""识别 CLI 回执中的未知执行状态，供调用者保留会话。"""
import json


class UncertainExecution(RuntimeError):
    pass


def decode_result(stdout, returncode, stderr, label):
    try:
        data = json.loads(stdout.lstrip('\ufeff\r\n '))
    except (ValueError, TypeError) as exc:
        raise UncertainExecution(f'{label}: CLI 回执无法解析，执行状态未知') from exc
    if not isinstance(data, dict) or 'ok' not in data:
        raise UncertainExecution(f'{label}: CLI 回执缺少状态')
    error = data.get('error')
    if isinstance(error, dict):
        code = str(error.get('code', '')).upper()
        cause = error.get('cause')
        state = str(cause.get('executionState', '') if isinstance(cause, dict) else '').upper()
        if 'TIMEOUT' in code or 'UNKNOWN' in state or 'RUNNING' in state:
            raise UncertainExecution(f'{label}: {error}')
    if returncode or not data['ok']:
        raise RuntimeError(f'{label}: {error or stderr}')
    return data.get('value')
