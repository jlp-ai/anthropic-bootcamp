<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div v-if="confirmation" class="confirmation" role="status">
        <span>{{ t('restocking.confirmation', { orderNumber: confirmation.order_number, days: confirmation.lead_time_days }) }}</span>
        <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="error">{{ submitError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
          <strong class="budget-value">{{ formatMoney(budget) }}</strong>
        </div>
        <div class="slider-wrapper">
          <input
            id="budget-slider"
            v-model.number="budget"
            type="range"
            min="0"
            :max="maxBudget"
            step="500"
            class="budget-slider"
            :aria-label="t('restocking.budgetLabel')"
          />
          <div class="slider-scale">
            <span>{{ formatMoney(0) }}</span>
            <span>{{ t('restocking.maxBudget', { amount: formatMoney(maxBudget) }) }}</span>
          </div>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatMoney(budget) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.totalCommitted') }}</div>
          <div class="stat-value">{{ formatMoneyExact(totalCommitted) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ formatMoneyExact(remainingBudget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsSelected') }}</div>
          <div class="stat-value">{{ recommendation.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendation') }}</h3>
          <button
            type="button"
            class="place-order"
            :disabled="recommendation.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendation.length === 0" class="empty-state">
          {{ t('restocking.empty') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.subtotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in recommendation" :key="line.sku">
                <td><strong>{{ line.sku }}</strong></td>
                <td>{{ translateProductName(line.name) }}</td>
                <td>
                  <span :class="['badge', line.trend]">{{ t(`trends.${line.trend}`) }}</span>
                </td>
                <td>
                  {{ line.quantity }}
                  <span v-if="line.partial" class="badge warning partial-badge">{{ t('restocking.partial') }}</span>
                </td>
                <td>{{ formatMoneyExact(line.unitCost) }}</td>
                <td><strong>{{ formatMoneyExact(line.subtotal) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, translateProductName } = useI18n()

const loading = ref(true)
const error = ref(null)
const forecasts = ref([])
const budget = ref(0)
const submitting = ref(false)
const submitError = ref(null)
const confirmation = ref(null)

const BUDGET_STEP = 500
const TREND_RANK = { increasing: 0, stable: 1 }

const formatMoney = (amount) => formatCurrency(amount, currentCurrency.value)
// Unit costs such as 4.20 or 12.50 must show their cents: rounding to whole dollars
// made line items ($4 x 450) disagree with their subtotal ($1,890).
const formatMoneyExact = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

// Units missing versus the forecast; never negative.
const getGap = (item) => Math.max(0, (item.forecasted_demand || 0) - (item.quantity_on_hand || 0))

// Items that can be restocked: demand not decreasing, a real gap and a known unit cost.
const candidates = computed(() =>
  forecasts.value
    .filter(item => item.trend !== 'decreasing' && item.unit_cost > 0 && getGap(item) > 0)
    .map(item => ({
      sku: item.item_sku,
      name: item.item_name,
      trend: item.trend,
      gap: getGap(item),
      unitCost: item.unit_cost
    }))
    // Increasing trend first, then largest gap first.
    .sort((a, b) => (TREND_RANK[a.trend] ?? 2) - (TREND_RANK[b.trend] ?? 2) || b.gap - a.gap)
)

// Slider maximum: cost of covering every gap, rounded up to the next 1000.
const maxBudget = computed(() => {
  const total = candidates.value.reduce((sum, c) => sum + c.gap * c.unitCost, 0)
  return Math.ceil(total / 1000) * 1000
})

// Greedy fill in priority order. The first item that does not fit entirely is
// reduced to the affordable quantity (flagged partial) and the fill stops there.
const recommendation = computed(() => {
  const lines = []
  let remaining = budget.value
  for (const c of candidates.value) {
    const fullCost = c.gap * c.unitCost
    if (fullCost <= remaining) {
      lines.push({ ...c, quantity: c.gap, subtotal: fullCost, partial: false })
      remaining -= fullCost
      continue
    }
    const affordable = Math.floor(remaining / c.unitCost)
    if (affordable > 0) {
      lines.push({ ...c, quantity: affordable, subtotal: affordable * c.unitCost, partial: true })
    }
    break
  }
  return lines
})

const totalCommitted = computed(() => recommendation.value.reduce((sum, l) => sum + l.subtotal, 0))
const remainingBudget = computed(() => Math.max(0, budget.value - totalCommitted.value))

// Default budget: half of the maximum, aligned on the slider step.
const resetBudget = () => {
  budget.value = Math.round(maxBudget.value / 2 / BUDGET_STEP) * BUDGET_STEP
}

const loadForecasts = async () => {
  try {
    loading.value = true
    error.value = null
    forecasts.value = await api.getDemandForecasts()
    resetBudget()
  } catch (err) {
    error.value = 'Failed to load demand forecasts: ' + err.message
    console.error('Load error:', err)
  } finally {
    loading.value = false
  }
}

const placeOrder = async () => {
  if (recommendation.value.length === 0 || submitting.value) return
  submitting.value = true
  submitError.value = null
  confirmation.value = null
  try {
    const order = await api.createRestockingOrder({
      items: recommendation.value.map(l => ({ sku: l.sku, quantity: l.quantity })),
      budget: budget.value
    })
    confirmation.value = order
    resetBudget()
  } catch (err) {
    // Surface the backend validation message when present (400 {detail}).
    const detail = err.response?.data?.detail
    submitError.value = typeof detail === 'string' ? detail : t('restocking.submitFailed')
    console.error('Order error:', err)
  } finally {
    submitting.value = false
  }
}

onMounted(loadForecasts)
</script>

<style scoped>
.budget-value {
  font-size: 1.25rem;
  color: #0f172a;
}

.slider-wrapper {
  padding: 0.5rem 0 0.25rem;
}

.budget-slider {
  width: 100%;
  height: 6px;
  appearance: none;
  background: #e2e8f0;
  border-radius: 3px;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #3b82f6;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}

.budget-slider::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #3b82f6;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}

.budget-slider:focus-visible {
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.35);
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.place-order {
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 500;
  cursor: pointer;
}

.place-order:hover:not(:disabled) {
  background: #2563eb;
}

.place-order:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.partial-badge {
  margin-left: 0.5rem;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.confirmation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1rem;
  padding: var(--space-4);
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  color: #166534;
}

.confirmation-link {
  color: #2563eb;
  font-weight: 500;
}
</style>
