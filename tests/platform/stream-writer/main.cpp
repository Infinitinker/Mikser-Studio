// stream-writer: a program the platform tests start with pipes for its standard streams. With no
// argument it writes outputText to its standard output and errorText to its standard error; with any
// argument it reports errorText as an error that stops the start, and ends with 0, since reporting it
// gives no result: the test reads the error stream instead. With no argument it ends with 0 when both
// texts were written, else with 1.
#include "platform/StandardStreams.h"
#include "platform/stream-writer/Texts.h"

using mikserstudio::platform::Stream;
using mikserstudio::platform::writeToStream;
using mikserstudio::platform::tests::errorText;
using mikserstudio::platform::tests::outputText;

int main(int argc, char** /*argv*/)
{
    if (argc > 1) {
        mikserstudio::platform::reportStartError(errorText);
        return 0;
    }
    const bool written = writeToStream(Stream::Output, outputText) && writeToStream(Stream::Error, errorText);
    return written ? 0 : 1;
}
