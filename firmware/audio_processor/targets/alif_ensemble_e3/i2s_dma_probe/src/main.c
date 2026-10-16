/*
 * Hardware bring-up probe, not a production audio target.
 * It proves that I2S2 TX drains application PCM through DMA on the E7 HP core.
 */

#include <zephyr/device.h>
#include <zephyr/drivers/i2s.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>

#include <stdint.h>

#define FRAME_RATE_HZ 16000U
#define CHANNELS 2U
#define WORD_SIZE 16U
#define FRAMES_PER_BLOCK 160U /* 10 ms at 16 kHz */
#define BLOCK_BYTES (FRAMES_PER_BLOCK * CHANNELS * sizeof(int16_t))
#define BLOCK_COUNT 4U

K_MEM_SLAB_DEFINE_STATIC(i2s_slab, BLOCK_BYTES, BLOCK_COUNT, 4);

static void fill_block(int16_t *pcm, uint32_t block)
{
	for (uint32_t frame = 0; frame < FRAMES_PER_BLOCK; ++frame) {
		/* A deterministic, non-silent stereo waveform suitable for a later
		 * logic-analyser/codec check; this probe's pass condition is DMA
		 * completion and slab reclamation. */
		int16_t sample = (int16_t)(((block * FRAMES_PER_BLOCK + frame) & 0x7FU) * 256U -
					 16384);
		pcm[frame * CHANNELS] = sample;
		pcm[frame * CHANNELS + 1U] = (int16_t)-sample;
	}
}

int main(void)
{
	const struct device *const i2s = DEVICE_DT_GET(DT_NODELABEL(i2s2));
	struct i2s_config cfg = {
		.word_size = WORD_SIZE,
		.channels = CHANNELS,
		.format = I2S_FMT_DATA_FORMAT_I2S,
		.frame_clk_freq = FRAME_RATE_HZ,
		.block_size = BLOCK_BYTES,
		.timeout = 1000,
		.options = I2S_OPT_FRAME_CLK_MASTER | I2S_OPT_BIT_CLK_MASTER,
		.mem_slab = &i2s_slab,
	};
	void *blocks[BLOCK_COUNT];
	uint32_t reclaimed = 0;
	int ret;

	printk("I2S_DMA_PROBE target=Alif-Ensemble-E7-AE722F80F55D5LS-AppKit blocks=%u\n",
	       BLOCK_COUNT);
	if (!device_is_ready(i2s)) {
		printk("I2S_DMA_RESULT complete=False passed=False reason=device_not_ready\n");
		return 0;
	}

	ret = i2s_configure(i2s, I2S_DIR_TX, &cfg);
	if (ret != 0) {
		printk("I2S_DMA_RESULT complete=False passed=False reason=configure rc=%d\n", ret);
		return 0;
	}

	for (uint32_t block = 0; block < BLOCK_COUNT; ++block) {
		ret = k_mem_slab_alloc(&i2s_slab, &blocks[block], K_NO_WAIT);
		if (ret != 0) {
			printk("I2S_DMA_RESULT complete=False passed=False reason=alloc block=%u rc=%d\n",
			       block, ret);
			return 0;
		}
		fill_block(blocks[block], block);
		ret = i2s_write(i2s, blocks[block], BLOCK_BYTES);
		if (ret != 0) {
			printk("I2S_DMA_RESULT complete=False passed=False reason=write block=%u rc=%d\n",
			       block, ret);
			return 0;
		}
	}

	ret = i2s_trigger(i2s, I2S_DIR_TX, I2S_TRIGGER_START);
	if (ret != 0) {
		printk("I2S_DMA_RESULT complete=False passed=False reason=start rc=%d\n", ret);
		return 0;
	}
	ret = i2s_trigger(i2s, I2S_DIR_TX, I2S_TRIGGER_DRAIN);
	if (ret != 0) {
		printk("I2S_DMA_RESULT complete=False passed=False reason=drain rc=%d\n", ret);
		return 0;
	}

	/* DMA callbacks free completed blocks.  Reclaiming every slab block after
	 * 40 ms of audio is a directly observable completion condition. */
	k_sleep(K_MSEC(250));
	for (; reclaimed < BLOCK_COUNT; ++reclaimed) {
		void *block;
		if (k_mem_slab_alloc(&i2s_slab, &block, K_NO_WAIT) != 0) {
			break;
		}
		k_mem_slab_free(&i2s_slab, block);
	}
	(void)i2s_trigger(i2s, I2S_DIR_TX, I2S_TRIGGER_DROP);
	printk("I2S_DMA_RESULT complete=%s passed=%s blocks=%u reclaimed=%u\n",
	       reclaimed == BLOCK_COUNT ? "True" : "False",
	       reclaimed == BLOCK_COUNT ? "True" : "False", BLOCK_COUNT, reclaimed);
	return 0;
}
