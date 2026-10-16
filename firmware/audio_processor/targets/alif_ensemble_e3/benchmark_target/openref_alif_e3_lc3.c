#include "openref_alif_e3_lc3.h"

#include <stddef.h>
#include <string.h>

#define OPENREF_ALIF_E3_LC3_FRAME_DURATION_US 10000
#define OPENREF_ALIF_E3_LC3_SAMPLE_RATE_HZ 16000

bool openref_alif_e3_lc3_init(openref_alif_e3_lc3_t *codec)
{
    if (codec == NULL) {
        return false;
    }
    memset(codec, 0, sizeof(*codec));
    codec->encoder = lc3_setup_encoder(
        OPENREF_ALIF_E3_LC3_FRAME_DURATION_US,
        OPENREF_ALIF_E3_LC3_SAMPLE_RATE_HZ, 0, &codec->encoder_memory);
    if (codec->encoder == NULL) {
        return false;
    }
    for (uint8_t index = 0u; index < OPENREF_AUDIO_REMOTE_SOURCES; index++) {
        codec->decoders[index] = lc3_setup_decoder(
            OPENREF_ALIF_E3_LC3_FRAME_DURATION_US,
            OPENREF_ALIF_E3_LC3_SAMPLE_RATE_HZ, 0,
            &codec->decoder_memory[index]);
        if (codec->decoders[index] == NULL) {
            return false;
        }
    }
    codec->initialized = true;
    return true;
}

bool openref_alif_e3_lc3_encode(
    void *context,
    const int16_t pcm[OPENREF_AUDIO_FRAME_SAMPLES],
    uint8_t codec_frame[OPENREF_AUDIO_CODEC_FRAME_BYTES])
{
    openref_alif_e3_lc3_t *codec = context;
    return codec != NULL && codec->initialized && pcm != NULL &&
        codec_frame != NULL &&
        lc3_encode(codec->encoder, LC3_PCM_FORMAT_S16, pcm, 1,
                   OPENREF_AUDIO_CODEC_FRAME_BYTES, codec_frame) == 0;
}

bool openref_alif_e3_lc3_decode(
    void *context,
    uint8_t decoder_index,
    const uint8_t codec_frame[OPENREF_AUDIO_CODEC_FRAME_BYTES],
    bool use_plc,
    int16_t pcm[OPENREF_AUDIO_FRAME_SAMPLES])
{
    openref_alif_e3_lc3_t *codec = context;
    if (codec == NULL || !codec->initialized ||
        decoder_index >= OPENREF_AUDIO_REMOTE_SOURCES || pcm == NULL ||
        (!use_plc && codec_frame == NULL)) {
        return false;
    }
    /* liblc3 uses a NULL frame to select its packet-loss-concealment path. */
    int status = lc3_decode(codec->decoders[decoder_index],
        use_plc ? NULL : codec_frame,
        use_plc ? 0 : OPENREF_AUDIO_CODEC_FRAME_BYTES,
        LC3_PCM_FORMAT_S16, pcm, 1);
    return status >= 0;
}
