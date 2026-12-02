#!/usr/bin/env python3
"""
营销归因漏斗图生成 - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --report-text "营销报告全文或核心段落文本" --async

功能：
    1. 入参校验与清洗
    2. 读取 AppKey 凭证（优先环境变量 SHOWAPI_APP_KEY，无则交互式输入）
    3. 发起异步任务提交请求（漏斗图生成）
    4. 响应解析、业务错误与网络异常捕获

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

# 工作流 ID（营销归因漏斗图生成）
FLOW_ID = "6a3b8e6c3c51f2c209002e8f"

# 异步任务提交地址
EXECUTE_URL = f"https://route.showapi.com/flow/execute/{FLOW_ID}"

# 画面比例合法取值
VALID_ASPECT_RATIOS = ["1:1", "3:4", "4:3", "16:9", "9:16"]


def execute_task(
    report_text: str,
    aspect_ratio: str = "16:9",
    mode: str = "sync"
) -> dict:
    """
    执行营销归因漏斗图生成任务

    Args:
        report_text: 用户提供的原始营销报告全文或核心段落文本（必填）
        aspect_ratio: 生成图的画面比例，可选 1:1, 3:4, 4:3, 16:9, 9:16，默认 16:9
        mode: 调用模式 async（异步，推荐）或 sync（同步）

    Returns:
        dict: 包含 showapi_res_body（task_id 等）、showapi_res_code 等字段的响应

    Raises:
        ValueError: 入参不合法时抛出
        Exception: 网络请求失败或 API 业务错误时抛出
    """
    # 0. 入参校验与清洗
    if not report_text or not str(report_text).strip():
        raise ValueError("report_text 不能为空，请提供营销报告全文或核心段落文本。")
    report_text = str(report_text).strip()

    if aspect_ratio not in VALID_ASPECT_RATIOS:
        raise ValueError(
            f"aspect_ratio 无效：{aspect_ratio}，可选值：{'、'.join(VALID_ASPECT_RATIOS)}"
        )

    if mode not in ("async", "sync"):
        raise ValueError(f"mode 无效：{mode}，仅支持 async 或 sync。")

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求体（字段名与工作流入参定义保持一致）
    payload = {
        "report_text": report_text,
        "aspect_ratio": aspect_ratio
    }

    headers = {
        "Content-Type": "application/json"
    }

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{EXECUTE_URL}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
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
    parser = argparse.ArgumentParser(description="营销归因漏斗图生成 - 执行任务")
    parser.add_argument(
        "--report-text", "-r",
        required=True,
        help="用户提供的原始营销报告全文或核心段落文本（必填）"
    )
    parser.add_argument(
        "--aspect-ratio", "-a",
        default="16:9",
        choices=VALID_ASPECT_RATIOS,
        help="生成图的画面比例，默认 16:9"
    )
    parser.add_argument(
        "--async",
        dest="mode",
        action="store_const",
        const="async",
        default="sync",
        help="使用异步模式（推荐，仅返回 task_id，不阻塞等待）"
    )

    args = parser.parse_args()

    result = execute_task(
        report_text=args.report_text,
        aspect_ratio=args.aspect_ratio,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()