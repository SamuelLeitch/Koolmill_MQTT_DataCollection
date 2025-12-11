path = "data_us_20250829_14_48_07.json";

lines = readlines(path, "EmptyLineRule","skip");

times = zeros(1,size(lines,1), "single");
data = zeros(1, size(lines,1), "single");


for i = 1:size(lines,1)

    % data{i} = jsondecode(lines(i));
    dec = jsondecode(lines(i));

    t_split = string(dec.timestamp).split("T");

    t = t_split{2};
    
    t = t(1:end-1);

    time = 0;

    values = string(t).split(":");

    for j = 1:size(values, 1)
        
        time = time + str2double(values(j)) * (60 ^(3-j));
        
    end

    bytes = dec.data(1:2);

    val = bytes(1)*(2^8) + bytes(2);

    times(i) = time;
    data(i) = val;

end

data = data / 4095;

sma = conv(data, [1/4 1/4 1/4 1/4], 'same');
iir = lowpass(data, 1, 10, ImpulseResponse="iir");
lp = lowpass(data, 1, 10);

% freq = fft(data(5000:6000));
% 
% Fs = 10;
% T = 1/Fs;
% % L = size(data,2);
% L = 1000;
% t = (0:L-1)*T;
% 
% P2 = abs(freq/L);
% P1 = P2(1:L/2+1);
% P1(2:end-1) = 2*P1(2:end-1);
% 
% f = Fs/L*(0:(L/2));
% plot(f, P1)

diff_lp = data-lp;
diff_iir = data-iir;

% plot(times, data);
% hold on;
% plot(times, lp);
% plot(times, iir);
% % plot(times, sma);
% hold off;
% 
% figure()
% 
% plot(times, diff_lp);
% hold on
% plot(times, diff_iir);
% hold off

figure();
plot(times, lp);

flp = gradient(lp, 0.1);

figure()

plot(times, flp);

hil = hilbert(flp);

figure()
plot(times, real(hil));
hold on
plot(times, imag(hil));
hold off