<script setup lang="ts">
/**
 * BrandMark —— 朝暮品牌标识
 *
 * 图形：墨黑新月环抱 + 珊瑚半圆日出 + 细梭形地平线，纯几何、无文字、无渐变。
 * 排版：默认「徽章 + 衬线中文」，`icon-only` 时只留徽章（收起侧栏 / 窄位）。
 *
 * 几何与 public/favicon.svg 保持一致：
 *   新月  圆心(16,16.4) r=10.6，自 32° 逆时针 296°，笔画 3.9
 *   日出  半径 5.2 半圆，圆心(16,19.6)
 *   地平线 y≈19.6，两端伸到 2.4 / 29.6，中段厚 1.2
 * 缩到 16px 时新月笔画 1.95px、日月间隙约 1.5px，不会糊成一块。
 *
 * 为什么不用 public/favicon.svg 直接当 img：
 * 徽章要跟随主题色（浅底用墨黑、深底反白），且 16px 需要单独调笔画，
 * 所以图形内联在组件里，颜色与尺寸都可控；favicon.svg 是同一套几何的静态副本。
 *
 * 用法：
 *   <BrandMark />                      顶栏、登录页
 *   <BrandMark size="sm" />            左栏、页脚
 *   <BrandMark icon-only />            收起态
 *   <BrandMark subtitle="ZHAOMU" />    首页大标题等宽裕位置
 */
withDefaults(
  defineProps<{
    /** 徽章高度：sm 22 / md 33 / lg 40 */
    size?: 'sm' | 'md' | 'lg'
    /** 只显示徽章，不显示「朝暮」二字 */
    iconOnly?: boolean
    /** 可选英文副标题；只在宽裕位置传，顶栏不要传 */
    subtitle?: string
    /** 徽章配色：light 墨黑主体（浅底），dark 反白主体（深底） */
    tone?: 'light' | 'dark'
  }>(),
  { size: 'md', iconOnly: false, subtitle: '', tone: 'light' },
)
</script>

<template>
  <span class="brandmark" :class="[`brandmark--${size}`, `brandmark--${tone}`, { 'is-icon-only': iconOnly }]">
    <svg
      class="brandmark__mark"
      viewBox="0 0 32 32"
      fill="none"
      role="img"
      aria-label="朝暮"
    >
      <title>朝暮</title>
      <!-- 日出：先画，地平线随后压上来 -->
      <path class="brandmark__sun" d="M10.8 19.6a5.2 5.2 0 0 1 10.4 0Z" />
      <!-- 新月：右上开口，逆时针环抱至右下 -->
      <path
        class="brandmark__moon"
        d="M25.0 10.8A10.6 10.6 0 1 0 25.0 22.0"
        stroke-width="3.9"
        stroke-linecap="round"
      />
      <!-- 地平线：细长梭形，两端收尖 -->
      <path class="brandmark__horizon" d="M2.4 19.6Q16 18.4 29.6 19.6Q16 20.8 2.4 19.6Z" />
    </svg>

    <span v-if="!iconOnly" class="brandmark__copy">
      <span class="brandmark__name">朝暮</span>
      <span v-if="subtitle" class="brandmark__sub">{{ subtitle }}</span>
    </span>
  </span>
</template>

<style scoped>
.brandmark {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: var(--text-strong, #16130f);
  white-space: nowrap;
  line-height: 1;
}

.brandmark__mark {
  display: block;
  flex: 0 0 auto;
  overflow: visible;
}

/* 徽章配色：主体 + 太阳 */
.brandmark__moon,
.brandmark__horizon {
  stroke: none;
}

.brandmark__moon {
  fill: none;
  stroke: currentColor;
}

.brandmark__horizon {
  fill: currentColor;
}

.brandmark__sun {
  fill: var(--primary, #b8412a);
}

.brandmark--dark {
  color: #faf7f2;
}

.brandmark--dark .brandmark__sun {
  fill: #ff8b72;
}

/* 尺寸：徽章高度与文字阶梯同步 */
.brandmark--sm .brandmark__mark {
  width: 22px;
  height: 22px;
}

.brandmark--md .brandmark__mark {
  width: 33px;
  height: 33px;
}

.brandmark--lg .brandmark__mark {
  width: 40px;
  height: 40px;
}

.brandmark__copy {
  display: inline-flex;
  flex-direction: column;
  gap: 3px;
}

.brandmark__name {
  font-family: var(--serif, "Noto Serif SC", "Songti SC", SimSun, Georgia, serif);
  font-weight: 600;
  letter-spacing: 0.06em;
}

.brandmark--sm .brandmark__name {
  font-size: 16px;
}

.brandmark--md .brandmark__name {
  font-size: 20px;
}

.brandmark--lg .brandmark__name {
  font-size: 32px;
}

.brandmark__sub {
  font-family: var(--sans, system-ui, sans-serif);
  font-size: 9.5px;
  font-weight: 500;
  letter-spacing: 0.22em;
  color: var(--muted-dim, #6b6259);
  text-transform: uppercase;
}

.brandmark--lg .brandmark__sub {
  font-size: 11px;
  letter-spacing: 0.3em;
}

.brandmark--dark .brandmark__sub {
  color: rgba(250, 247, 242, 0.62);
}
</style>
