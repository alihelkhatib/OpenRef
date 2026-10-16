#ifndef OPENREF_AUDIO_PROTOCOL_TEST_FG23_H
#define OPENREF_AUDIO_PROTOCOL_TEST_FG23_H

#include <stdbool.h>

#include "openref_audio_link_fg23.h"

bool openref_audio_protocol_test_fg23_init(openref_audio_fg23_t *adapter);
void openref_audio_protocol_test_fg23_process(void);

#endif
