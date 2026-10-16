/*
 * Hardware bring-up probe, not a production audio target.
 * It proves only that PDM RX reaches a DMA buffer on the E7 HP core.
 */

#include <zephyr/audio/dmic.h>
#include <zephyr/drivers/pdm/pdm_alif.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/sys_io.h>
#include <zephyr/sys/printk.h>

#include <stdint.h>

#define SAMPLE_RATE_HZ 16000U
#define SAMPLE_BITS 16U
#define SAMPLE_COUNT 1600U
#define BLOCK_BYTES (SAMPLE_COUNT * sizeof(int16_t))
#define BLOCK_COUNT 4U
#define PROBE_BLOCKS 32U

/* PDM register offsets, mirrored from Alif's Zephyr driver solely to make a
 * failed hardware probe diagnosable without changing the driver. */
#define PDM_REG_CONFIG 0x00U
#define PDM_REG_FIFO_STATUS 0x0CU
#define PDM_REG_WARN_STATUS 0x14U
#define PDM_REG_INTERRUPT_ENABLE 0x1CU
#define PDM_REGISTER_BASE DT_REG_ADDR(DT_NODELABEL(pdm))

K_MEM_SLAB_DEFINE_STATIC(pdm_slab, BLOCK_BYTES, BLOCK_COUNT, 4);

/* Alif's AppKit bare-metal PDM demo supplies these settings for the two
 * on-board microphones (PDM_C2/PDM_D2, channels 4 and 5).  The DMA path can
 * complete without them but produces zero-valued PCM, which is not evidence
 * of microphone capture. */
static struct pdm_ch_config appkit_ch4 = {
	.ch_num = 4,
	.ch_fir_coef = {0x00000001, 0x00000003, 0x00000003, 0x000007F4,
			0x00000004, 0x000007ED, 0x000007F5, 0x000007F4,
			0x000007D3, 0x000007FE, 0x000007BC, 0x000007E5,
			0x000007D9, 0x00000793, 0x00000029, 0x0000072C,
			0x00000072, 0x000002FD},
	.ch_iir_coef = 0x00000004,
};

static struct pdm_ch_config appkit_ch5 = {
	.ch_num = 5,
	.ch_fir_coef = {0x00000000, 0x000007FF, 0x00000000, 0x00000004,
			0x00000004, 0x000007FC, 0x00000000, 0x000007FB,
			0x000007E4, 0x00000000, 0x0000002B, 0x00000009,
			0x00000793, 0x000006F8, 0x00000045, 0x00000178},
	.ch_iir_coef = 0x00000004,
};

static uint32_t abs_i16(int16_t value)
{
	return value < 0 ? (uint32_t)(-(int32_t)value) : (uint32_t)value;
}

int main(void)
{
	const struct device *const pdm = DEVICE_DT_GET(DT_NODELABEL(pdm));
	struct pcm_stream_cfg stream = {
		.pcm_width = SAMPLE_BITS,
		.mem_slab = &pdm_slab,
		.pcm_rate = SAMPLE_RATE_HZ,
		.block_size = BLOCK_BYTES,
	};
	struct dmic_cfg config = {
		.io = {
			.min_pdm_clk_freq = 1000000,
			.max_pdm_clk_freq = 3500000,
			.min_pdm_clk_dc = 40,
			.max_pdm_clk_dc = 60,
		},
		.streams = &stream,
		.channel = {
			.req_num_streams = 1,
			/* Alif's AppKit PDM demo documents PDM_C2/PDM_D2 as the
			 * on-board microphone pair on channels 4 and 5.  Enabling both
			 * matters: the DMA driver reads the physical pair FIFO, then
			 * compacts it to the selected channels. */
			.req_num_chan = 2,
			.req_chan_map_lo = PDM_MASK_CHANNEL_4 | PDM_MASK_CHANNEL_5,
		},
	};
	uint64_t absolute_sum = 0;
	int16_t minimum = INT16_MAX;
	int16_t maximum = INT16_MIN;
	uint32_t samples = 0;
	int ret;

	printk("PDM_DMA_PROBE target=Alif-Ensemble-E7-AE722F80F55D5LS-AppKit blocks=%u\n",
	       PROBE_BLOCKS);
	if (!device_is_ready(pdm)) {
		printk("PDM_DMA_RESULT complete=False passed=False reason=device_not_ready\n");
		return 0;
	}

	ret = dmic_configure(pdm, &config);
	if (ret != 0) {
		printk("PDM_DMA_RESULT complete=False passed=False reason=configure rc=%d\n", ret);
		return 0;
	}

	/* Alif's PDM driver leaves the operating mode and per-channel DSP
	 * configuration to the application. */
	pdm_set_ch_phase(pdm, 4, 0x0000001F);
	pdm_set_ch_gain(pdm, 4, 0x0000000D);
	pdm_channel_config(pdm, &appkit_ch4);
	pdm_set_ch_phase(pdm, 5, 0x00000003);
	pdm_set_ch_gain(pdm, 5, 0x00000013);
	pdm_channel_config(pdm, &appkit_ch5);
	/* The vendor PDM mode map assigns mode 2 to 16 kHz / decimation 32.
	 * Mode 1 is its 8 kHz standard-voice setting and is not suitable for the
	 * OpenRef 16 kHz workload. */
	pdm_mode(pdm, PDM_MODE_HIGH_QUALITY_512_CLK_FRQ);
	ret = dmic_trigger(pdm, DMIC_TRIGGER_START);
	if (ret != 0) {
		printk("PDM_DMA_RESULT complete=False passed=False reason=start rc=%d\n", ret);
		return 0;
	}

	/* Let the microphone clock and DMA request run before reporting the
	 * peripheral state.  A nonzero FIFO status proves PDM input, while no
	 * completed buffer then isolates the fault to the DMA/event path. */
	k_sleep(K_MSEC(100));
	printk("PDM_DMA_DIAG config=0x%08x fifo=0x%08x warn=0x%08x irq_en=0x%08x\n",
	       sys_read32(PDM_REGISTER_BASE + PDM_REG_CONFIG),
	       sys_read32(PDM_REGISTER_BASE + PDM_REG_FIFO_STATUS),
	       sys_read32(PDM_REGISTER_BASE + PDM_REG_WARN_STATUS),
	       sys_read32(PDM_REGISTER_BASE + PDM_REG_INTERRUPT_ENABLE));

	for (uint32_t block = 0; block < PROBE_BLOCKS; ++block) {
		void *buffer = NULL;
		uint32_t bytes = 0;
		ret = dmic_read(pdm, 0, &buffer, &bytes, 1000);
		if (ret != 0 || buffer == NULL || bytes != BLOCK_BYTES) {
			printk("PDM_DMA_RESULT complete=False passed=False reason=read block=%u rc=%d bytes=%u fifo=0x%08x warn=0x%08x\n",
			       block, ret, bytes,
			       sys_read32(PDM_REGISTER_BASE + PDM_REG_FIFO_STATUS),
			       sys_read32(PDM_REGISTER_BASE + PDM_REG_WARN_STATUS));
			(void)dmic_trigger(pdm, DMIC_TRIGGER_STOP);
			return 0;
		}

		const int16_t *pcm = buffer;
		for (uint32_t sample = 0; sample < SAMPLE_COUNT; ++sample) {
			if (pcm[sample] < minimum) {
				minimum = pcm[sample];
			}
			if (pcm[sample] > maximum) {
				maximum = pcm[sample];
			}
			absolute_sum += abs_i16(pcm[sample]);
		}
		samples += SAMPLE_COUNT;
		k_mem_slab_free(&pdm_slab, buffer);
	}

	ret = dmic_trigger(pdm, DMIC_TRIGGER_STOP);
	printk("PDM_DMA_RESULT complete=True passed=%s blocks=%u samples=%u min=%d max=%d mean_abs=%u stop_rc=%d\n",
	       ret == 0 ? "True" : "False", PROBE_BLOCKS, samples, minimum, maximum,
	       (uint32_t)(absolute_sum / samples), ret);
	return 0;
}
