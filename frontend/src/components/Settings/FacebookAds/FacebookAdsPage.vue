<template>
  <div class="flex-1 p-6 h-full overflow-hidden">
    <BusinessManagerList
      v-if="step === 'list'"
      @updateStep="updateStep"
    />
    <BusinessManagerDetail
      v-else-if="step === 'detail'"
      :business="selectedBusiness"
      @updateStep="updateStep"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import BusinessManagerList from './BusinessManagerList.vue'
import BusinessManagerDetail from './BusinessManagerDetail.vue'

const step = ref('list')
const selectedBusiness = ref(null)

function updateStep(newStep, data) {
  step.value = newStep
  if (data !== undefined) selectedBusiness.value = data
}
</script>
