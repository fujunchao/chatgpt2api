"""图片模型名称、路由和参数约束；不依赖运行时服务或账号数据。"""

from __future__ import annotations

from collections.abc import Mapping
import re


IMAGE_MODEL_PLAN_TYPES = ("plus", "team", "pro")
CODEX_IMAGE_MODEL = "codex-gpt-image-2"
# 这是本项目的 Web 兼容入口，不是已验证的官方图片引擎标识。
WEB_AUTO_IMAGE_MODEL = "gpt-image-2.5"
LEGACY_WEB_IMAGE_MODELS = frozenset({"gpt-image-2", WEB_AUTO_IMAGE_MODEL})
# 2.6 通过网页会话显式请求变体；短名的 Sunburst 默认值属于本地约定。
WEB_IMAGE_26_UPSTREAM_MODELS = {
    "gpt-image-2.6": "gpt-image-2.6-sunburst",
    "gpt-image-2.6-sunburst": "gpt-image-2.6-sunburst",
    "gpt-image-2.6-flare": "gpt-image-2.6-flare",
}
WEB_IMAGE_26_MODELS = frozenset(WEB_IMAGE_26_UPSTREAM_MODELS)
WEB_IMAGE_MODELS = LEGACY_WEB_IMAGE_MODELS | WEB_IMAGE_26_MODELS
GPT_IMAGE_25_MODELS = frozenset({
    "gpt-image-2.5-flare",
    "gpt-image-2.5-sunburst",
})

# 裸变体名与带 codex- 的名称都走 Codex；不猜测网页端的 2.5 model slug。
# 通用 Codex 2.5 别名明确选择 Flare，不能悄悄降级成 2.0。
CODEX_TOOL_MODELS = {
    CODEX_IMAGE_MODEL: "gpt-image-2",
    **{model: model for model in GPT_IMAGE_25_MODELS},
    "codex-gpt-image-2.5": "gpt-image-2.5-flare",
    "codex-gpt-image-2.5-flare": "gpt-image-2.5-flare",
    "codex-gpt-image-2.5-sunburst": "gpt-image-2.5-sunburst",
}
CODEX_IMAGE_MODELS = frozenset(CODEX_TOOL_MODELS)
CODEX_PREFIXABLE_MODELS = frozenset(model for model in CODEX_IMAGE_MODELS if model.startswith("codex-"))
BASE_IMAGE_MODELS = WEB_IMAGE_MODELS | CODEX_IMAGE_MODELS
PREFIXED_CODEX_IMAGE_MODELS = frozenset(
    f"{plan}-{model}"
    for plan in IMAGE_MODEL_PLAN_TYPES
    for model in CODEX_PREFIXABLE_MODELS
)
IMAGE_MODELS = BASE_IMAGE_MODELS | PREFIXED_CODEX_IMAGE_MODELS
PUBLIC_IMAGE_MODELS = IMAGE_MODELS
IMAGE_QUALITIES = ("auto", "low", "medium", "high")
IMAGE_25_QUALITIES = (*IMAGE_QUALITIES, "xhigh", "max")
WEB_IMAGE_26_NATIVE_OPTIONS = (
    "output_format", "output_compression", "compression", "complexity", "frame_count",
    "frame_duration_ms", "partial_images", "svg", "markup", "background", "moderation",
    "input_fidelity", "seed",
)

# 网页 2.6 通道只产出 PNG（实测 IHDR color type=2 或 6，视提示词而定）。
# 静态格式的默认值与「不透明」这类要求是客户端的无损兼容值：接受，但不透传。
WEB_IMAGE_26_COMPATIBLE_OUTPUT_FORMATS = frozenset({"png", "gif"})
WEB_IMAGE_26_COMPATIBLE_BACKGROUNDS = frozenset({"auto", "opaque"})
# 这些格式是本通道确实做不到的主动选择，必须报错，但要给出可操作的说法。
WEB_IMAGE_26_UNSUPPORTED_OUTPUT_FORMATS = frozenset({"jpeg", "jpg", "webp", "svg"})

# 透明底在本通道是「能出、但不认参数」：网页协议没有 background 字段，模型靠提示词理解。
# 实测（2026-12-10）同一模型同一尺寸：提示词写透明 → RGBA PNG（alpha=0 占 60-88%）；
# 明说不透明 → RGB PNG。所以这里把参数翻译成提示词要求，让 background=transparent 真能兑现。
WEB_IMAGE_26_TRANSPARENT_PROMPT_SUFFIX = "，透明背景（真正的 alpha 透明通道），只保留主体，不要任何背景"
WEB_IMAGE_26_TRANSPARENT_INTENT_RE = re.compile(
    r"透明背景|透明底|透明通道|transparent\s*background|alpha\s*channel", re.I,
)


def apply_transparent_background(prompt: str, background: object) -> str:
    """把 background=transparent 翻成提示词要求；其它取值原样返回。"""
    if not isinstance(background, str) or background.strip().lower() != "transparent":
        return prompt
    if WEB_IMAGE_26_TRANSPARENT_INTENT_RE.search(prompt):
        return prompt
    return f"{prompt}{WEB_IMAGE_26_TRANSPARENT_PROMPT_SUFFIX}"


class ImageModelParameterError(ValueError):
    def __init__(self, message: str, param: str, *, code: str | None = None):
        super().__init__(message)
        self.param = param
        self.code = code


def split_image_model(model: object) -> tuple[str | None, str | None]:
    normalized = str(model or "").strip().lower()
    if normalized in BASE_IMAGE_MODELS:
        return None, normalized
    for plan in IMAGE_MODEL_PLAN_TYPES:
        prefix = f"{plan}-"
        if normalized.startswith(prefix) and normalized[len(prefix):] in CODEX_PREFIXABLE_MODELS:
            return plan, normalized[len(prefix):]
    return None, None


def is_supported_image_model(model: object) -> bool:
    return split_image_model(model)[1] is not None


def is_codex_image_model(model: object) -> bool:
    return split_image_model(model)[1] in CODEX_IMAGE_MODELS


def is_web_auto_image_model(model: object) -> bool:
    """识别显式的 Web 自动入口，不把它视为已确认的 2.5 引擎。"""
    return split_image_model(model)[1] == WEB_AUTO_IMAGE_MODEL


def is_web_image_26_model(model: object) -> bool:
    """识别网页 2.6 请求名称，不据此声明账号具有该变体权限。"""
    return split_image_model(model)[1] in WEB_IMAGE_26_MODELS


def codex_tool_model(model: object) -> str:
    base_model = split_image_model(model)[1]
    if base_model not in CODEX_TOOL_MODELS:
        raise ImageModelParameterError("unsupported Codex image model", "model")
    return CODEX_TOOL_MODELS[base_model]


def is_gpt_image_25_model(model: object) -> bool:
    return CODEX_TOOL_MODELS.get(split_image_model(model)[1] or "") in GPT_IMAGE_25_MODELS


def image_model_qualities(model: object) -> tuple[str, ...]:
    return IMAGE_25_QUALITIES if is_gpt_image_25_model(model) else IMAGE_QUALITIES


def validate_web_image_26_request_options(model: object, options: Mapping[str, object]) -> dict[str, object]:
    """规范化本地输出目标；网页原生控制仍在入口明确拒绝。

    两类「客户端默认值」按无损兼容处理（接受但不透传网页协议）：
    1. `output_format="png"`——绝大多数客户端固定发送的静态默认值；
    2. `background="auto"` / `"opaque"`——本通道本来就只产出不透明 PNG，
       这两个值不要求任何额外能力，没有任何可观察的行为差异。

    确实做不到的主动选择（JPEG/WebP/SVG、transparent 等）仍在这里拒绝，
    但提示语说明「为什么做不到、可以怎么做」，而不是一句「尚不支持」。
    """
    if not is_web_image_26_model(model):
        if str(options.get("output_format") or "").strip().lower() == "gif":
            raise ImageModelParameterError("实验 GIF 生成只支持网页 Image 2.6 模型", "output_format")
        return {}
    normalized: dict[str, object] = {}
    gif_requested = str(options.get("output_format") or "").strip().lower() == "gif"
    for name in WEB_IMAGE_26_NATIVE_OPTIONS:
        value = options.get(name)
        # PNG 是客户端兼容默认值，GIF 是本地验收目标；两者均不透传网页协议。
        if name == "output_format" and isinstance(value, str) and value.strip().lower() in WEB_IMAGE_26_COMPATIBLE_OUTPUT_FORMATS:
            normalized[name] = value.strip().lower()
            continue
        if name == "output_format" and isinstance(value, str) and value.strip().lower() in WEB_IMAGE_26_UNSUPPORTED_OUTPUT_FORMATS:
            raise ImageModelParameterError(
                "网页 Image 2.6 只输出 PNG；请改用 output_format=\"png\"（或 \"gif\" 取动画），"
                "需要 JPEG/WebP 请在拿到 PNG 后本地转码",
                name,
            )
        # background 的 auto / opaque 不要求任何本通道未具备的能力：接受但直接丢弃。
        # 注意不要写进 normalized——那是「要透传给网页协议」的字典，
        # ConversationRequest 也没有 background 字段，塞进去会 TypeError。
        if name == "background" and isinstance(value, str) and value.strip().lower() in WEB_IMAGE_26_COMPATIBLE_BACKGROUNDS:
            continue
        if name == "background" and isinstance(value, str) and value.strip().lower() == "transparent":
            # 本通道能出真透明图（实测 RGBA PNG、alpha=0 占 60-88%），只是要靠提示词
            # 表达而非原生参数。所以不能拒绝，也不能干丢——原样交给下游，
            # 由 ConversationRequest 把它翻成提示词要求（见 WEB_IMAGE_26_TRANSPARENT_PROMPT_SUFFIX）。
            normalized[name] = "transparent"
            continue
        if gif_requested and name in {"frame_count", "frame_duration_ms"} and value is not None:
            lower, upper = (2, 16) if name == "frame_count" else (20, 2000)
            if (
                isinstance(value, bool) or not isinstance(value, (int, str))
                or not re.fullmatch(r"[0-9]+", str(value).strip())
                or not lower <= int(str(value).strip()) <= upper
            ):
                raise ImageModelParameterError(
                    f"GIF 提示参数 {name} 须为 {lower}–{upper} 之间的整数", name,
                    code="invalid_parameter",
                )
            normalized[name] = int(str(value).strip())
            continue
        if value is not None:
            raise ImageModelParameterError(f"网页 Image 2.6 尚不支持原生参数 {name}", name)
    return normalized


def validate_image_options(model: object, size: object, quality: object) -> tuple[object, str]:
    """按通道校验选项；网页的尺寸与质量仍仅作为提示。"""
    if is_web_image_26_model(model):
        normalized_quality = str(quality or "auto").strip().lower()
        if normalized_quality not in IMAGE_QUALITIES:
            raise ImageModelParameterError("网页质量只能为 auto、low、medium、high", "quality")
        normalized_size = str(size if size is not None else "").strip().lower()
        if normalized_size in {"", "auto"}:
            return None, normalized_quality
        if not re.fullmatch(r"[1-9]\d{0,4}x[1-9]\d{0,4}", normalized_size):
            raise ImageModelParameterError("网页尺寸提示须为 auto 或 WIDTHxHEIGHT", "size")
        return normalized_size, normalized_quality
    if not is_gpt_image_25_model(model):
        return size, str(quality or "auto")
    normalized_quality = str(quality or "auto").strip().lower()
    if normalized_quality not in IMAGE_25_QUALITIES:
        raise ImageModelParameterError(
            "quality must be one of auto, low, medium, high, xhigh, max", "quality",
        )
    normalized_size = str(size or "").strip().lower()
    if normalized_size in {"", "auto"}:
        return normalized_size or None, normalized_quality
    match = re.fullmatch(r"(\d{1,5})x(\d{1,5})", normalized_size)
    if not match:
        raise ImageModelParameterError("size must be auto or WIDTHxHEIGHT", "size")
    width, height = map(int, match.groups())
    if (
        width <= 0 or height <= 0
        or width % 16 or height % 16
        or max(width, height) > 3840
        or max(width, height) > 3 * min(width, height)
        or not 655_360 <= width * height <= 8_294_400
    ):
        raise ImageModelParameterError(
            "size requires multiples of 16, edges <= 3840, aspect ratio <= 3:1, "
            "and 655360-8294400 pixels", "size",
        )
    return normalized_size, normalized_quality
