<template>
  <div class="heatmap-wrapper">
    <div ref="chart" class="heatmap"></div>
  </div>
</template>

<script>
import Plotly from 'plotly.js-dist-min'

export default {
  props: {
    probs: {
      type: Array,
      default: () => []
    },
    positions: {
      type: Array,
      default: null
    },
    labels: {
      type: Array,
      default: null
    }
  },
  mounted () {
    this.draw()
  },
  watch: {
    probs: {
      handler () {
        this.draw()
      },
      deep: true
    },
    positions () {
      this.draw()
    },
    labels () {
      this.draw()
    }
  },
  computed: {
    yPositions () {
      if (this.positions && this.positions.length === this.probs.length) {
        return this.positions
      }
      return this.probs.map((_, idx) => idx + 1)
    },
    yLabels () {
      if (this.labels && this.labels.length === this.probs.length) {
        return this.labels
      }
      return this.yPositions
    }
  },
  methods: {
    draw () {
      if (!this.probs || !this.probs.length) return
      const yPositions = this.yPositions
      const yLabels = this.yLabels
      const data = [
        {
          z: [this.probs],
          y: ['Layer risk'],
          type: 'heatmap',
          colorscale: [
            [0, '#d9f0ff'],
            [0.5, '#ffe9a1'],
            [1, '#ffb347']
          ],
          showscale: true
        },
        {
          x: this.probs,
          y: yPositions,
          type: 'scatter',
          mode: 'lines+markers',
          marker: { color: '#f97316', size: 6 },
          name: 'Risk Curve',
          xaxis: 'x2',
          yaxis: 'y2'
        }
      ]
      const layout = {
        grid: { rows: 1, columns: 2, pattern: 'independent' },
        xaxis: { title: 'Probability', range: [0, 1], showgrid: false },
        yaxis: { showticklabels: false, showgrid: false },
        xaxis2: { title: 'Probability', range: [0, 1] },
        yaxis2: {
          title: 'Layer #',
          autorange: 'reversed',
          tickmode: 'array',
          tickvals: yPositions,
          ticktext: yLabels.map(label => String(label))
        },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        margin: { t: 10, r: 10, l: 40, b: 40 },
        height: 260
      }
      Plotly.react(this.$refs.chart, data, layout, { responsive: true, displayModeBar: false })
    }
  }
}
</script>

<style scoped>
.heatmap-wrapper {
  width: 100%;
}

.heatmap {
  width: 100%;
}
</style>
