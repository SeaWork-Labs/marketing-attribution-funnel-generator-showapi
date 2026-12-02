#!/usr/bin/env python3
"""
营销归因漏斗图生成 - 异步任务查询接口（真实调用时使用）
调用方式: python scripts/query_task.py --task-id "任务ID"

功能：
    1. task_id 入参校验、数据清洗与格式化
    2. 读取 AppKey 凭证（优先环境变量 SHOWAPI_APP_KEY，无则交互式输入）
    3. 查询异步任务状态与结果（漏斗图URL、结构化归因数据、生图提示词）
    4. 响应解析、业务错误与网络异常捕获

说明：
    请在每一轮轮询后，将返回的核心内容即时同步反馈给用户，循环调用本脚本
    直至任务完成（漏斗图生成环节内部轮询最长 600 秒）。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse

# 异步任务查询地址模板
QUERY_URL_TEMPLATE = "https://route.showapi.com/flow/task/query/{task_id}"


def _clean_task_id(task_id: str) -> str:
    """
    task_id 入参校验、数据清洗与格式化

    Args:
        task_id: 原始任务ID字符串

    Returns:
        str: 清洗后的任务ID（去除首尾空白）

    Raises:
        ValueError: task_id 为空或不合法时抛出
    """
    if task_id is None:
        raise ValueError("task_id 不能为空，请传入异步提交任务时返回的任务ID。")

    task_id = str(task_id).strip().strip('"').strip("'")

    if not task_id:
        raise ValueError("task_id 不能为空，请传入异步提交任务时返回的任务ID。")

    if any(ch.isspace() for ch in task_id):
        raise ValueError("task_id 不合法：任务ID中不应包含空白字符，请检查后重试。")

    return task_id


def query_task(task_id: str) -> dict:
    """
    查询异步任务结果

    Args:
        task_id: 异步任务ID（execute_task.py 提交任务时返回）

    Returns:
        dict: 任务查询结果，包含任务状态、structured_funnel_data、
              funnel_image_url、optimized_prompt 等字段
    """
    # 0. 入参校验与清洗
    task_id = _clean_task_id(task_id)

    # 1. 获取凭证：优先环境变量，无则运行时交互式询问
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求
    url = QUERY_URL_TEMPLATE.format(task_id=urllib.parse.quote(task_id))
    headers = {
        "Content-Type": "application/json"
    }

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(full_url, headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="营销归因漏斗图生成 - 异步任务查询")
    parser.add_argument(
        "--task-id", "-t",
        required=True,
        help="异步任务ID（execute_task.py 提交任务时返回）"
    )

    args = parser.parse_args()

    result = query_task(args.task_id)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()